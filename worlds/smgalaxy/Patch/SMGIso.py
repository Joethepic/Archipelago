import logging
import os
import requests
import shutil
import struct
import sys
import tempfile

from wiithon import DOL, WiiIsoPatcher, FSTFile, WiiIsoReader
from wiithon.builder.disc_builder import fakesign_tmd
from wiithon.crypto.part_writer import CryptPartWriter
from wiithon.disc.layout import PART_H3_OFFSET, H3_TABLE_SIZE, TMD_DATA_SIZE_OFFSET

from .extensions import SMGObject
from .SMGObjects.Mario import Mario
from .SMGObjects.Gateway import Gateway
from .SMGObjects.PatchFile import PatchFile
from .SMGObjects.PowerStar import PowerStar
from .SMGObjects.SurprisedGalaxy import SurprisedGalaxy
from .SMGObjects.TitleScreen import TitleScreen
from .SMGStages.AstroDome import AstroDomes
from ..Constants.constants import CLIENT_VERSION, DOL_VERSION, PATCH_LOGGER, PETARI_ZIP_MD5, PATCH_FILE_SIZE
from ..Constants.patch_constants import PATCH_FILE_PATH
from ..SMGSettings import get_base_rom_path, verify_base_rom


logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

class SMGIso:
    @staticmethod
    def create_iso(target: str) -> None:
        """
        Creates a new modded ISO to use for AP. Gets initialised with an empty patch file internally.
        Uses the iso_file path from host.yaml as the base iso.
        """
        verify_base_rom()

        def replace_dol(dol: DOL, game_version: str) -> None:
            logger.info("Replacing the game's executable...")

            with open(_generate_dol(game_version), "rb") as f:
                new_dol = DOL.read(f)

            dol.__dict__.clear()
            dol.__dict__.update(new_dol.__dict__)
        
        logger.info("Opening vanilla ISO...")
        
        with WiiIsoPatcher(get_base_rom_path()) as patcher:
            SMGObject.patcher = patcher
            
            objects: list[SMGObject] = [
                PowerStar(),
                TitleScreen(),
                Mario(False), # Mario
                Mario(True), # Luigi
                SurprisedGalaxy(),
                Gateway(),
                AstroDomes(),
            ]
            
            for object in objects:
                logger.debug(f"Updating {object.path}...")
                object.update()
            
            patcher.patch_dol(replace_dol, patcher.title_id)

            logger.debug(f"Allocating {PATCH_FILE_SIZE} bytes for internal patch file.")
            patcher.add_file(PATCH_FILE_PATH, bytes(PATCH_FILE_SIZE))

            patcher.title_id = patcher.title_id[:4] + "02"
            patcher.title = f"AP SUPER MARIO GALAXY {CLIENT_VERSION}"

            logger.info("Building modded ISO...")

            patcher.build(target, _log_progress)

    @staticmethod
    def update_iso(patch_path: str, iso_path: str) -> None:
        """
        Updates the modded iso to use a new patch file.
        """
        patch = PatchFile()

        logger.info("Parsing patch file...")

        patch_data = patch.parse(patch_path)

        # In-place swap of PATCH_FILE_PATH
        with WiiIsoReader(iso_path) as reader:
            entry = reader.get_data_partition()
            partition = reader.open_partition(entry)

        node: FSTFile = partition.fst.find_node(PATCH_FILE_PATH)
        header = partition.header

        tmd_start = entry.offset + header.tmd_offset

        with open(iso_path, "r+b") as f:
            f.seek(entry.offset + PART_H3_OFFSET)
            h3 = bytearray(f.read(H3_TABLE_SIZE))

            writer = CryptPartWriter(f, entry.offset + header.data_offset, header.ticket.title_key)
            writer.h3_table = h3

            writer.seek(node.offset)
            writer.write(patch_data + bytes(PATCH_FILE_SIZE - len(patch_data)))
            writer.close()

            f.seek(entry.offset + PART_H3_OFFSET)
            f.write(h3)

            f.seek(tmd_start)
            tmd = bytearray(f.read(header.tmd_size))
            data_size = struct.unpack_from(">Q", tmd, TMD_DATA_SIZE_OFFSET)[0]
            fakesign_tmd(tmd, h3, data_size)

            f.seek(tmd_start)
            f.write(tmd)

def _log_progress(progress: int) -> None:
    logger.info(f"Progress: {progress}")

def _generate_dol(game_version: str) -> str:
    """Create a new DOL based on the decompilation and AP specific changes."""
    temp_dir = _get_temp_dol_path()
    petari_dir = os.path.join(temp_dir, f"Petari-{DOL_VERSION[1:]}")
    built_dol_path = os.path.join(temp_dir, game_version, "main.dol")

    # Return if a built dol already exists
    if os.path.exists(built_dol_path):
        logger.info("Built DOL already exists. Skipping.")
        return built_dol_path

    os.makedirs(temp_dir, exist_ok=True)

    # Download the decompilation repository
    if not os.path.exists(petari_dir):
        repo_url = f"https://github.com/Fl-ppie/Petari/archive/refs/tags/{DOL_VERSION}.zip"
        logger.info(f"Downloading repository: {repo_url}...")

        # Get the decompilation repo
        with requests.get(repo_url, stream=True) as response:
            response.raise_for_status()
            logger.info("Downloaded successfully.")

            petari_zip_path = os.path.join(temp_dir, "Petari.zip")

            # Extract the zip to a local dir
            logger.info("Extracting download...")
            with open(petari_zip_path, "wb") as new_zip:
                for chunk in response.iter_content(chunk_size=8192):
                    new_zip.write(chunk)

        logger.info("Verifying downloaded file...")

        # Verify the downloaded zip file
        import hashlib
        with open(petari_zip_path, "rb") as petari_zip:
            file_md5 = hashlib.file_digest(petari_zip, "md5").hexdigest().lower()
            if file_md5 != PETARI_ZIP_MD5:
                logger.error(f"Petari hash does not match.\nGot: {file_md5}, expected: {PETARI_ZIP_MD5}.")
                raise ValueError(f"Petari hash does not match.\nGot: {file_md5}, expected: {PETARI_ZIP_MD5}.")

        logger.info("Unzipping downloaded file...")
        
        # Unzip the file and remove it
        import zipfile
        with zipfile.ZipFile(petari_zip_path, "r") as petari_zip:
            petari_zip.extractall(temp_dir)
        os.remove(petari_zip_path)

    logger.debug("Getting original DOL.")

    # Get the DOL from the ROM and place it for ninja to read
    orig_dir = os.path.join(petari_dir, "orig", game_version, "sys")
    os.makedirs(orig_dir, exist_ok=True)

    orig_dol_path = os.path.join(orig_dir, "main.dol")
    if not os.path.exists(orig_dol_path):
        from wiithon import WiiIsoPatcher
        with WiiIsoPatcher(get_base_rom_path()) as patcher, open(orig_dol_path, "wb") as f:
            f.write(patcher.read_dol().to_bytes())

    logging.info("Compiling new DOL...")

    import subprocess

    # Generate build.ninja if it doesn't exist
    build_ninja_path = os.path.join(petari_dir, "build.ninja")
    if not os.path.exists(build_ninja_path):
        subprocess.run([sys.executable, "configure.py", "-v", game_version, "--no-progress"], cwd=petari_dir, check=True)

    logger.debug("Running ninja.")

    # Run ninja and produce a new dol
    with subprocess.Popen(["ninja"], cwd=petari_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as ninja:
        for line in ninja.stdout:
            line: str

            if line.startswith("#"):
                continue

            segment: str = line.split(" ")[0]
            if not (segment.startswith("[") and segment.endswith("]")):
                continue

            a, b = segment.replace("[", "").replace("]", "").split("/")

            logger.info(f"Progress: {int(int(a)/int(b) * 100)}")

    # TODO: verify that the DOL has the hash that we expect

    # Move the dol to the correct place
    ninja_dol_path = os.path.join(petari_dir, "build", game_version, "main.dol")
    os.makedirs(os.path.dirname(built_dol_path))
    os.replace(ninja_dol_path, built_dol_path)

    logger.info("Cleaning up...")

    # Remove temporary directory
    shutil.rmtree(petari_dir)

    return built_dol_path

def _get_temp_dol_path() -> str:
    """Gets a temp file based on the current OS, then a subdirectory for game, version, and dol version."""
    return os.path.join(tempfile.gettempdir(), "super_mario_galaxy", CLIENT_VERSION, f"dol-{DOL_VERSION}")
