import os
import settings

from .Constants.constants import CLEAN_MD5S, GAME_NAME, EXPECTED_GAME_IDS, ROM_INFOS, InvalidCleanISOError, PATCH_LOGGER

class EmulatorExecutable(settings.UserFilePath):
    """
    Emulator executable path. Automatically starts rom upon patching completion.
    If using Flatpak, specify the path here.
    """
    is_exe = True
    description = "The path for emulator executable. If using Flatpak, specify this path instead."

class EmulatorAdditionalArguments(list):
    """ Additional arugments to be passed in when auto starting emulator."""
    pass

class EmulatorSettings(settings.Group):
    """Various Emulator specific settings (such as Dolphin)"""
    path: EmulatorExecutable = EmulatorExecutable()
    additional_args: EmulatorAdditionalArguments = EmulatorAdditionalArguments()
    auto_start: bool = True

class ISOFile(settings.OptionalUserFilePath):
    """Locate your vanilla Super Mario Galaxy ISO (absolute)"""
    description = "Super Mario Galaxy ISO"
    md5s = CLEAN_MD5S
    copy_to = None

class ModDestination(settings.OptionalUserFolderPath):
    """Locate your modded AP Super Mario Galaxy ISO directory (absolute)"""
    description = "AP Super Mario Galaxy ISO directory"
    copy_to = None

class DolphinProcessName(str):
    """The name of the Dolphin process to connect to. Leave blank for system default."""
    pass

class SuperMarioGalaxySettings(settings.Group):
    """Various Super Mario Galaxy Settings"""
    iso_file: ISOFile = ISOFile("")
    mod_destination: ModDestination = ModDestination("/")
    dolphin_settings: EmulatorSettings = EmulatorSettings()
    dolphin_process_name: DolphinProcessName = DolphinProcessName("")
    _dumping = True

def set_base_rom_path(path: str) -> None:
    """Set the base rom path in the host.yaml settings."""
    if not(os.path.exists(path) and os.path.isfile(path)):
        return

    options: settings.Settings = settings.get_settings()
    options["smgalaxy.world_options"]["iso_file"] = path
    options.save()

def get_base_rom_path() -> str:
    """Gets the base rom path from the host.yaml settings."""
    options: settings.Settings = settings.get_settings()
    return options["smgalaxy.world_options"]["iso_file"]

def set_modded_rom_dir(path: str) -> None:
    """Set the directory of the modded rom in the host.yaml settings."""
    if not(os.path.exists(path) and os.path.isdir(path)):
        return
    
    options: settings.Settings = settings.get_settings()
    options["smgalaxy.world_options"]["mod_destination"] = path
    options.save()

def get_modded_rom_dir() -> str:
    """Gets the directory of the modded rom from the host.yaml settings."""
    options: settings.Settings = settings.get_settings()
    return options["smgalaxy.world_options"]["mod_destination"]

def verify_base_rom() -> None:
    from logging import getLogger

    """Verifies that the base Vanilla ROM against a few rules. First, the file is of type ISO, second, the MD5
    of the file matches against the one we expect, and third, we had a game id in the file that matches the games
    official one."""
    # Verify if the provided ISO file is a valid file extension and contains a valid Game ID.
    # Based on some similar code from (MIT License): https://github.com/LagoLunatic/wwrando
    # Verifies we have a valid installation of Super Mario Galaxy. There are some regional file differences.
    logger = getLogger(PATCH_LOGGER)
    logger.info(f"Verifying if the provided ISO is a valid copy of {GAME_NAME}...")

    base_rom_path = get_base_rom_path()

    # Reads the first few bytes of the file to verify the game id
    with open(base_rom_path, "rb") as f:
        # Grab the Magic Code and Game_ID with the file still open
        game_id = f.read(6).decode("shift_jis")
    
    magic = game_id[:4]
    logger.info(f"Magic Code: {magic}; Game ID: {game_id}")

    if magic == "CISO":
        raise InvalidCleanISOError(f"The provided ISO is in CISO format. The {GAME_NAME} randomizer " +
            "only supports ISOs in ISO format.")
    elif game_id not in EXPECTED_GAME_IDS:
        raise InvalidCleanISOError(f"Non-{GAME_NAME} game detected. Please re-select the vanilla " +
                f"{GAME_NAME} ISO.")

    rom_info = ROM_INFOS[EXPECTED_GAME_IDS.index(game_id)]
    logger.info(f"Detected a {rom_info.region} {GAME_NAME} ISO.")
    logger.info("Verifying hash...")

    # Now validate the rom with the expected hashes
    try:
        ISOFile.validate(base_rom_path)
    except:
        raise InvalidCleanISOError(f"Invalid vanilla {GAME_NAME} ISO.\nYour ISO may be corrupted or your " +
            f"MD5 hashes do not match.\nCorrect ISO MD5 hash: {int(rom_info.md5, 16):032x}")

    logger.info("Hash verified!")

    return
