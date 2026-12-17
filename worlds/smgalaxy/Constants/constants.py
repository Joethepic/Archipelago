from enum import IntEnum
from typing import NamedTuple

# Client Constants
AP_WORLD_VERSION_NAME: str = "APWorldVersion"
CLIENT_VERSION: str = "V0.1.0"
DOL_VERSION: str = "V0.1.1"
PETARI_ZIP_MD5 = "7ae4a419e82bf32804823be2fb1e1ef1"
CLIENT_NAME: str = "SMG Client"
GAME_NAME: str = "Super Mario Galaxy"

PATCH_FILE_SIZE = 0x10000

class RomInfo(NamedTuple):
    game_id: str
    md5: str
    region: str

ROM_INFOS = [
    RomInfo("RMGJ01", "de205dd5e379f5bd2e0fcea8cae9497b", "JAP"),
    RomInfo("RMGE01", "f99a97f9ae4dccd1db45e9aaab9cebd8", "USA"),
    RomInfo("RMGP01", "a8c962d1922f7521dc4b07348e4e8a51", "PAL"),
    RomInfo("RMGK01", "6d015e6dd8136157073ce6400dddd427", "KOR"),
]

EXPECTED_GAME_IDS: list[str] = [info.game_id for info in ROM_INFOS]
CLEAN_MD5S: list[str] = [info.md5 for info in ROM_INFOS]

# Patch Window
PATCH_LOGGER: str = "SMG Patcher Logger"
DEFAULT_PATCHING_MESSAGE: str = "Start patching!"
DEFAULT_PATCH_MESSAGE: str = "No patch file selected"
DEFAULT_BASE_MESSAGE: str = "No vanilla iso file selected"
DEFAULT_DESTINATION_MESSAGE: str = "No destination folder selected"

WAIT_TIMER_LONG_TIMEOUT: int = 5
WAIT_TIMER_SHORT_TIMEOUT: float = 0.125

# All the dolphin connection messages used in the client
CONNECTION_REFUSED_STATUS: str = f"Detected a non-randomized ROM for SMG. Please close and load a different one. Retrying in {WAIT_TIMER_LONG_TIMEOUT} seconds..."
CONNECTION_LOST_STATUS: str = "Dolphin connection was lost. Please restart your emulator and make sure SMG is running."
NO_SLOT_NAME_STATUS: str = f"No slot name was detected. Ensure a randomized ROM is loaded. Retrying in {WAIT_TIMER_LONG_TIMEOUT} seconds..."
CONNECTION_VERIFY_SERVER: str = "Dolphin was confirmed to be opened and ready, Connect to the server when ready..."
CONNECTION_INITIAL_STATUS: str = f"Dolphin emulator was not detected to be running. Retrying in {WAIT_TIMER_LONG_TIMEOUT} seconds..."
DOLPHIN_DIDNT_LOAD_ROM_CORRECTLY: str = "Dolphin did not load the ROM correctly. Close only the game / dolphin launcher and try again..."
CONNECTION_CONNECTED_STATUS: str = "Dolphin is connected, AP is connected, Ready to play SMG!"
AP_REFUSED_STATUS: str = "AP Refused to connect for one or more reasons, see above for more details."

DEFAULT_DEATHLINK_COOLDOWN = 10 * 60
DEFAULT_DEATHLINK_COOLDOWN = 10 * 60
DEATH_MESSAGES = [
    "got sucked into a black hole",
    "ran into a goomba",
    "fell into the void",
    "got trampled by Bowser",
    "failed to rescue Princess Peach",
    "missed the power star",
    "missed the grand star"
    "flew too close to the sun"
]

# Star colours
COLOUR_FILLER = (0, 238, 238)
COLOUR_PROGRESSION = (175, 153, 249)
COLOUR_USEFUL = (109, 139, 232)
COLOUR_TRAP = (250, 128, 114)

# Colors
WHITE = (255,  255,  255)
RED = (255,  0,  0)
PINK = (240, 67, 205)
ORANGE = (247, 161, 2)
GREEN = (0,128,  0)
YELLOW = (255, 247, 0)
BLUE = (0,  0,255)
PURPLE = (128,  0,128)
BLACK = (0, 0, 0)
BROWN = (165, 42, 42)
GRAY = (128,128,128)
COLOURS: dict[str, tuple[int, int, int]] = {"Red": RED,
                                           "Orange": ORANGE,
                                           "Yellow": YELLOW,
                                           "Green" : GREEN,
                                           "Blue"  : BLUE,
                                           "Purple": PURPLE,
                                           "Black" : BLACK,
                                           "Brown" : BROWN,
                                           "White" : WHITE,
                                           "Pink"  : PINK,
                                           "Gray"  : GRAY}

class PowerStarColorEnum(IntEnum):
    YELLOW = 0
    BLUE = 1
    GREEN = 2
    RED = 3

class InvalidCleanISOError(Exception): pass
