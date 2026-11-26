import os, sys, tempfile, zipfile, json, shutil
import ssl, certifi, urllib.request, requests
from typing import Any
from logging import getLogger

import Utils
from .SMGClientHelpers import GalaxyDestination, GalaxyShuffle
from ..SMGSettings import get_base_rom_path
from ..Constants.constants import GAME_NAME, CLIENT_NAME, CLIENT_VERSION, DOL_VERSION, PETARI_ZIP_MD5, \
    AP_WORLD_VERSION_NAME

from worlds.Files import APAutoPatchInterface, AutoPatchRegister


class SuperMarioGalaxyRandomiser(APAutoPatchInterface, metaclass=AutoPatchRegister):
    game = GAME_NAME
    patch_file_ending = ".apsmg"
    result_file_ending = ".iso"
    input_path: str

    def __init__(self, apsmg_path: str, *args: Any, **kwargs: Any):
        super(SuperMarioGalaxyRandomiser, self).__init__(*args, **kwargs)
        self.input_path = apsmg_path
        self._client_logger = getLogger(CLIENT_NAME)

    def patch(self, target: str) -> None:
        vanilla_rom_path = get_base_rom_path()

        try:
            self.create_iso(vanilla_rom_path, target) # Does not have hash verification, will want ot add
        except ImportError as ex:
            self._client_logger.warning("Error while trying to import third party dependencies. Details: " + str(ex))
            self._update_deps()
            self.create_iso(vanilla_rom_path, target)

    def _update_deps(self):
        self._client_logger.info("Updating SMG dependencies...")
        local_dir_path = _get_temp_folder_name()

        # Skip install if already present for this version
        if os.path.isdir(local_dir_path) and os.listdir(local_dir_path):
            self._client_logger.info(f"SMG Dependencies already exist, including them in sys.path: {local_dir_path}")
            sys.path.insert(0, local_dir_path)
            return

        lib_path = _get_archive_name()
        self._client_logger.info(f"Dependency archive name to use: {lib_path}")
        os.makedirs(local_dir_path, exist_ok=True)
        self.download_lib_zip(local_dir_path, lib_path)

        self._client_logger.info(f"Appending the following SMG to sys path to get dependencies correctly: {local_dir_path}")
        sys.path.insert(0, local_dir_path)

    def _generate_dol(self, vanilla_rom_path: str, game_version: str) -> str:
        """Create a new DOL based on the decompilation and AP specific changes."""
        temp_dir = _get_temp_dol_path()
        petari_dir = os.path.join(temp_dir, f"Petari-{DOL_VERSION[1:]}")
        built_dol_path = os.path.join(temp_dir, game_version, "main.dol")

        # Return if a built dol already exists
        if os.path.exists(built_dol_path):
            print("Built DOL already exists")
            return built_dol_path

        os.makedirs(temp_dir, exist_ok=True)

        # Download the decompilation repository
        if not os.path.exists(petari_dir):
            print("Downloading repository")

            # Get the decompilation repo
            with requests.get(f"https://github.com/Fl-ppie/Petari/archive/refs/tags/{DOL_VERSION}.zip", stream=True) as response:
                response.raise_for_status()

                petari_zip_path = os.path.join(temp_dir, "Petari.zip")

                # Extract the zip to a local dir
                with open(petari_zip_path, "wb") as new_zip:
                    for chunk in response.iter_content(chunk_size=8192):
                        new_zip.write(chunk)

            print("Verifying downloaded file")

            # Verify the downloaded zip file
            import hashlib
            with open(petari_zip_path, "rb") as petari_zip:
                file_md5 = hashlib.file_digest(petari_zip, "md5").hexdigest().lower()
                if file_md5 != PETARI_ZIP_MD5:
                    raise ValueError(f"Petari hash does not match.\nGot: {file_md5}, expected: {PETARI_ZIP_MD5}.")

            print("Unzipping file")
            
            # Unzip the file and remove it
            import zipfile
            with zipfile.ZipFile(petari_zip_path, "r") as petari_zip:
                petari_zip.extractall(temp_dir)
            os.remove(petari_zip_path)

        print("Getting original DOL")

        # Get the DOL from the ROM and place it for ninja to read
        orig_dir = os.path.join(petari_dir, "orig", game_version, "sys")
        os.makedirs(orig_dir, exist_ok=True)

        orig_dol_path = os.path.join(orig_dir, "main.dol")
        if not os.path.exists(orig_dol_path):
            from wiithon import WiiIsoPatcher
            with WiiIsoPatcher(vanilla_rom_path) as patcher, open(orig_dol_path, "wb") as f:
                f.write(patcher.read_dol().to_bytes())

        print("Generating new DOL")

        import subprocess

        # Generate build.ninja if it doesn't exist
        build_ninja_path = os.path.join(petari_dir, "build.ninja")
        if not os.path.exists(build_ninja_path):
            subprocess.run([sys.executable, "configure.py", "-v", game_version, "--no-progress"], cwd=petari_dir, check=True)

        # Run ninja and produce a new dol
        subprocess.run(["ninja"], cwd=petari_dir)

        # TODO: verify that the DOL has the hash that we expect

        # Move the dol to the correct place
        ninja_dol_path = os.path.join(petari_dir, "build", game_version, "main.dol")
        os.makedirs(os.path.dirname(built_dol_path))
        os.replace(ninja_dol_path, built_dol_path)

        print("Cleaning up")

        # Remove temporary directory
        shutil.rmtree(petari_dir)

        return built_dol_path

    def create_iso(self, vanilla_rom_path: str, target: str):
        try:
            from wiithon import WiiIsoPatcher
            from wiithon.formats.dol import DOL
        except:
            raise ImportError(f"Cannot continue patching {GAME_NAME} due to missing libraries.")

        built_dol_path = self._generate_dol(vanilla_rom_path, "RMGE01")

        from .Patch import Patch
        with WiiIsoPatcher(vanilla_rom_path) as patcher:
            # Get the data from the generated output to use for patching
            with zipfile.ZipFile(self.input_path, "r") as zf:
                output = json.loads(zf.read("patch.json").decode('shift-jis'))

            _check_server_version(output)

            patch = Patch(patcher, output)

            galaxies: dict[str, str] = patch.galaxies
            galaxy_counts: dict[str, int] = patch.counts
            dome_shuffle = {i: int(patch.dome_shuffle[f"Dome {i}"].removeprefix("Dome ")) for i in range(1, 7)}

            galaxy_shuffle: list[GalaxyDestination] = GalaxyShuffle(galaxies).galaxy_destinations

            dome_galaxies = [galaxy for galaxy in galaxy_shuffle if galaxy.type == "dome"]
            luma_galaxies = [galaxy for galaxy in galaxy_shuffle if galaxy.type == "luma"]
            gateway_galaxy = [galaxy for galaxy in galaxy_shuffle if galaxy.type == "gateway"][0]

            patch.update(dome_galaxies, dome_shuffle, luma_galaxies, galaxy_counts, gateway_galaxy)

            #patcher.add_file("/Archipelago/Patch.arc", bytes(0x1000))

            def dol_patch(dol: DOL):
                with open(built_dol_path, "rb") as f:
                    built_dol = DOL.read(f)
                dol.__dict__.clear()
                dol.__dict__.update(built_dol.__dict__)
                #patch.build_dol(dol)
                #patch.update_dol(dome_galaxies, luma_galaxies, dome_shuffle, galaxy_counts, gateway_galaxy)
            
            patcher.patch_dol(dol_patch)
            patcher.build(target)

            print("Finished!")

    def download_lib_zip(self, tmp_dir_path: str, lib_path: str) -> None:
        self._client_logger.info("Getting missing dependencies for Super Mario Galaxy from remote source.")
        lib_path_base = f"https://github.com/Joethepic/Archipelago/releases/download/smg-{CLIENT_VERSION}"
        download_path = f"{lib_path_base}/{lib_path}.zip"
        temp_zip_path = os.path.join(tmp_dir_path, "temp.zip")

        try:
            with requests.get(download_path, stream=True) as response:
                response.raise_for_status()
                with open(temp_zip_path, 'wb') as created_zip:
                    for chunk in response.iter_content(chunk_size=8192):
                        created_zip.write(chunk)
        except Exception as downloadEx:
            self._client_logger.error(
                "While trying to download SMG dependencies from the release page, an unexpected error " +
                f"occurred while using the requests library. Additional details: {str(downloadEx)}")
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            with urllib.request.urlopen(download_path, context=ssl_context) as response, \
                    open(temp_zip_path, 'wb') as created_zip:
                created_zip.write(response.read())

        with zipfile.ZipFile(temp_zip_path) as z:
            z.extractall(tmp_dir_path)

def _get_temp_dol_path() -> str:
    """Gets a temp file based on the current OS, then a subdirectory for game, version, and dol version."""
    return os.path.join(tempfile.gettempdir(), "super_mario_galaxy", CLIENT_VERSION, f"dol-{DOL_VERSION}")

def _get_temp_folder_name() -> str:
    """Gets a temp file based on the current OS, then a subdirectory for game, version, and libs."""
    return os.path.join(tempfile.gettempdir(), "super_mario_galaxy", CLIENT_VERSION, "libs")

def _get_archive_name() -> str:
    if not (Utils.is_linux or Utils.is_windows):
        message = f"Your OS is not supported with this randomizer {sys.platform}."
        raise RuntimeError(message)

    lib_path = ""
    if Utils.is_windows:
        lib_path = f"lib-windows{sys.version_info.major}-{sys.version_info.minor}"
    elif Utils.is_linux:
        lib_path = f"lib-linux{sys.version_info.major}-{sys.version_info.minor}"

    return lib_path

def _check_server_version(ap_output: dict):
    """Compares the version provided in the patch manifest against the client's version."""
    ap_world_version: str = ap_output[AP_WORLD_VERSION_NAME]
    if ap_world_version != CLIENT_VERSION:
        raise Utils.VersionException(f"Error! Server was generated with a different {GAME_NAME} " +
             f"APWorld version.\nThe client version is {CLIENT_VERSION}!\nPlease verify you are using the " +
             f"same APWorld as the generator, which is '{ap_world_version}'")
