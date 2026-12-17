import asyncio
import certifi
import json
import logging
import os
from pathlib import Path
import requests
import ssl
import sys
import tempfile
import urllib.request
import zipfile

import Utils
from worlds.Files import APAutoPatchInterface, AutoPatchRegister
from .SMGIso import SMGIso
from ..Constants.constants import GAME_NAME, CLIENT_VERSION, PATCH_LOGGER, AP_WORLD_VERSION_NAME


logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

class SuperMarioGalaxyRandomiser(APAutoPatchInterface, metaclass=AutoPatchRegister):
    game = GAME_NAME
    patch_file_ending = ".apsmg"
    result_file_ending = ".iso"

    def patch(self, patch_path) -> bool:
        from .PatchWindow import PatchWindow

        window = PatchWindow(patch_path)

        # Wrap asyncly such that tasks can be created inside
        asyncio.run(window.async_run())

        return window.success

    @staticmethod
    def try_patch(patch_path: str, base_iso_path: str, destination_dir: str) -> bool:
        valid_input: bool = True

        if not patch_path:
            logger.error("No patch path is selected.")
            valid_input = False
        
        if not base_iso_path:
            logger.error("No vanilla ISO is selected.")
            valid_input = False

        if not destination_dir:
            logger.error("No destination folder is selected.")
            valid_input = False

        try:
            with zipfile.ZipFile(patch_path, "r") as zf:
                output = json.loads(zf.read("patch.json").decode('shift-jis'))
        except Exception as e:
            logger.error(f"There was an error trying to read the patch file.\nDetails ({type(e).__name__}): {e}")
            return False
        
        ap_world_version: str = output[AP_WORLD_VERSION_NAME]
        if ap_world_version != CLIENT_VERSION:
            logger.error(f"Error! Server was generated with a different {GAME_NAME} " +
                f"APWorld version.\nThe client version is {CLIENT_VERSION}!\nPlease verify you are using the " +
                f"same APWorld as the generator, which is '{ap_world_version}'")
            valid_input = False

        modded_isos = _find_modded_isos(destination_dir)
        if len(modded_isos) > 1:
            logger.error("Multiple valid modded ISO's found:")
            for modded_iso in modded_isos:
                logger.info(modded_iso)
            valid_input = False
        
        if not valid_input:
            logger.info("Unable to start patching. Fix the above errors and try again.")
            return False

        if len(modded_isos) == 0:
            logger.info("No valid modded ISO found. Creating one instead...")

            name = os.path.basename(patch_path).removesuffix(".apsmg")
            target = os.path.join(destination_dir, name + '.iso')

            try:
                SMGIso.create_iso(target)
            except ModuleNotFoundError:
                _update_deps()
                return SuperMarioGalaxyRandomiser.try_patch(patch_path, base_iso_path, destination_dir)
            except Exception as e:
                logger.error(e)
                return False
        else:
            target = modded_isos[0]

        try:
            SMGIso.update_iso(patch_path, target)
        except ModuleNotFoundError:
            _update_deps()
            return SuperMarioGalaxyRandomiser.try_patch(patch_path, base_iso_path, destination_dir)
        except Exception as e:
            logger.error(f"{type(e)}: {e}")
            return False
        
        return True

def _update_deps():
    logger.info("Updating SMG dependencies and trying again...")
    local_dir_path = _get_temp_folder_name()

    # Skip install if already present for this version
    if os.path.isdir(local_dir_path) and os.listdir(local_dir_path):
        logger.debug(f"SMG Dependencies already exist, including them in sys.path: {local_dir_path}")
        sys.path.insert(0, local_dir_path)
        return

    lib_path = _get_archive_name()
    logger.debug(f"Dependency archive name to use: {lib_path}")
    os.makedirs(local_dir_path, exist_ok=True)
    download_lib_zip(local_dir_path, lib_path)

    logger.debug(f"Appending the following SMG to sys path to get dependencies correctly: {local_dir_path}")
    sys.path.insert(0, local_dir_path)

def download_lib_zip(tmp_dir_path: str, lib_path: str) -> None:
    logger.info("Getting missing dependencies for Super Mario Galaxy from remote source.")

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
        logger.error(
            "While trying to download SMG dependencies from the release page, an unexpected error " +
            f"occurred while using the requests library. Additional details: {str(downloadEx)}")
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(download_path, context=ssl_context) as response, \
                open(temp_zip_path, 'wb') as created_zip:
            created_zip.write(response.read())

    with zipfile.ZipFile(temp_zip_path) as z:
        z.extractall(tmp_dir_path)

def _find_modded_isos(dir: str) -> list[str]:
    valid_isos = []
    for file in Path(dir).rglob("*.iso"):
        with open(file, "rb") as f:
            game_id = f.read(6).decode()

        if game_id[:3] != "RMG":
            continue

        if game_id[4:] == "01":
            continue

        valid_isos.append(file)
    return valid_isos

def _get_temp_folder_name() -> str:
    """Gets a temp file based on the current OS, then a subdirectory for game, version, and libs."""
    return os.path.join(tempfile.gettempdir(), "super_mario_galaxy", CLIENT_VERSION, "libs")

def _get_archive_name() -> str:
    if Utils.is_windows:
        return f"lib-windows{sys.version_info.major}-{sys.version_info.minor}"
    elif Utils.is_linux:
        return f"lib-linux{sys.version_info.major}-{sys.version_info.minor}"

    raise RuntimeError(f"Your OS is not supported with this randomizer {sys.platform}.")
