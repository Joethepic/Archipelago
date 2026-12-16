from enum import IntEnum, StrEnum
from importlib import resources
from importlib.abc import Traversable
from typing import NamedTuple

from BaseClasses import ItemClassification

from .constants import PowerStarColorEnum
from .Names.region_names import GATEWAY
from ..regions import region_list

# PATHS
ASTRO_DOME_ENTRANCE_PATH = "/ObjectData/AstroDomeEntrance{0}.arc"
OBJECT_DATA_PATH = "/ObjectData/"
GATEWAY_PATH: str = "/ObjectData/AstroChildRoom.arc"
GATEWAY_BDL_NAME = "astrochildroom.bdl"
MARIO_PATH = "/ObjectData/Mario.arc"
LUIGI_PATH = "/ObjectData/Luigi.arc"
SURPRISED_GALAXY_PATH = "/ObjectData/MiniSurprisedGalaxy.arc"
ASTRO_DOME_PATH = "/StageData/AstroDome.arc"
ASTRO_DOME_SCENARIO_PATH = "/StageData/AstroDome/AstroDomeScenario.arc"
ASTRO_GALAXY_PATH: str = "/StageData/AstroGalaxy.arc"
POWER_STAR_PATH = "/ObjectData/PowerStar.arc"
TITLE_SCREEN_LOGO_PATH = "/LayoutData/TitleLogo.arc"
PATCH_FILE_PATH = "/Archipelago/Patch.arc"
TEXTURES_MARIO_FILE_PATH = "/Archipelago/TexturesMario.arc"
TEXTURES_LUIGI_FILE_PATH = "/Archipelago/TexturesLuigi.arc"

PROJECT_ROOT: Traversable = resources.files("worlds.smgalaxy")

# ASTRODOMEENTRANCES
class Domes(StrEnum):
    TERRACE = "Observatory"
    FOUNTAIN = "Well"
    KITCHEN = "Kitchen"
    BEDROOM = "BedRoom"
    ENGINE = "Machine"
    GARDEN = "Tower"

# GATEWAY
MINIATURE_GATEWAY_NAME: str = "MiniHeavensDoorGalaxy"

# MARIO
WHITE = (255, 255, 255)
OLD_CAP_COLOUR = (181, 0, 0)
OLD_GLOVES_COLOUR = (153, 153, 153)

class MarioParts(StrEnum):
    HAT = "Hat"
    OVERALLS = "Overalls"
    SHOES = "Shoes"
    GLOVES = "Gloves"

# ASTRODOME
PLACEMENT_PATH = "/jmp/placement/"
START_PATH = "/jmp/start/"
OBJINFO_FILE_NAME = "objinfo"
STARTINFO_FILE_NAME = "startinfo"

class ObjInfoFieldNames(StrEnum):
    NAME = "name"
    L_ID = "l_id"
    OBJECT_ARGUMENT0 = "Obj_arg0"
    OBJECT_ARGUMENT1 = "Obj_arg1"
    OBJECT_ARGUMENT2 = "Obj_arg2"
    OBJECT_ARGUMENT3 = "Obj_arg3"
    OBJECT_ARGUMENT4 = "Obj_arg4"
    OBJECT_ARGUMENT5 = "Obj_arg5"
    OBJECT_ARGUMENT6 = "Obj_arg6"
    OBJECT_ARGUMENT7 = "Obj_arg7"
    CAMERA_SET_ID = "CameraSetId"
    SWITCH_APPEAR = "SW_APPEAR"
    SWITCH_DEAD = "SW_DEAD"
    SWITCH_A = "SW_A"
    SWITCH_B = "SW_B"
    SWITCH_SLEEP = "SW_SLEEP"
    MESSAGE_ID = "MessageId"
    POSITION_X = "pos_x"
    POSITION_Y = "pos_y"
    POSITION_Z = "pos_z"
    DIRECTION_X = "dir_x"
    DIRECTION_Y = "dir_y"
    DIRECTION_Z = "dir_z"
    SCALE_X = "scale_x"
    SCALE_Y = "scale_y"
    SCALE_Z = "scale_z"
    CAST_ID = "CastId"
    VIEW_GROUP_ID = "ViewGroupId"
    SHAPE_MODEL_NUMBER = "ShapeModelNo"
    COMMON_PATH_ID = "CommonPath_ID"
    CLIPPING_GROUP_ID = "ClippingGroupId"
    GROUP_ID = "GroupId"
    DEMO_GROUP_ID = "DemoGroupId"
    MAP_PARTS_ID = "MapParts_ID"

class DestinationType(StrEnum):
    DOME = "Dome"
    HUNGRY_LUMA = "Hungry Luma"
    LAUNCH_STAR = "Launch Star"
    GATEWAY = "Gateway"

class GalaxyDestination(NamedTuple):
    old_name: str
    new_name: str
    destination_type: DestinationType
    dome_index: int
    orbit_index: int

class GalaxyType(IntEnum):
    MAJOR = 0
    MINOR = 1
    BOSS = 2

index_to_layer = {1: 'layera',
                  2: 'layerb',
                  3: 'layerc',
                  4: 'layerd',
                  5: 'layere',
                  6: 'layerf'}

# ASTRODOMESCENARIO
SCENARIO_DATA_FILE_NAME = "/scenariodata.bcsv"

class ScenarioDataFieldName(StrEnum):
    SCENARIO_NUMBER = "ScenarioNo"
    SCENARIO_NAME = "ScenarioName"
    POWER_STAR_ID = "PowerStarId"
    APPEAR_POWER_STAR_OBJect = "AppearPowerStarObj"
    COMET = "Comet"
    LUIGI_MODE_TIMER = "LuigiModeTimer"
    ASTRO_DOME = "AstroDome"
    IS_HIDDEN = "IsHidden"
    ERROR_CHECK = "ErrorCheck"

# ASTROGALAXY
ASTRO_DOME_ENTRANCE_NAME: str = "AstroDomeEntrance"

COMMON_PATH: str = "/jmp/placement/common/" #TODO add stage name root folder once wiithon fixes it.
LAYERA_PATH: str = "/jmp/placement/layera/"
LAYERB_PATH: str = "/jmp/placement/layerb/"
LAYERE_PATH: str = "/jmp/placement/layere/"
LAYERF_PATH: str = "/jmp/placement/layerf/"
LAYERG_PATH: str = "/jmp/placement/layerg/"

# TitleScreen
TITLE_SCREEN_LOGO_FILE_PATH = "/timg/mytitlelogo.tpl"
TITLE_SCREEN_BRLYT_PATH = "/blyt/titlelogo.brlyt"

# SMGDOL
GATEWAY_IN_GAME: str = region_list[GATEWAY].in_game_name
SURPRISED_BDL_BASE_NAME: str = "minisurprisedgalaxy.bdl"
SURPRISED_BTK_BASE_NAME: str = "minisurprisedgalaxy.btk"

NAME_TO_CREATE_FUNCTION_START_ADDRESS = 0x80533980
NAME_TO_CREATE_FUNCTION_ELEMENT_COUNT = 1183
NAME_TO_CREATE_FUNCTION_ELEMENT_SIZE = 0xC

NAME_TO_ARCHIVE_START_ADDRESS = 0x805370f4
NAME_TO_ARCHIVE_ELEMENT_COUNT = 440
NAME_TO_ARCHIVE_ELEMENT_SIZE = 0x8

NAME_TO_MAKE_ARCHIVE_LIST_FUNCTION_START_ADDRESS = 0x80537eb4
NAME_TO_MAKE_ARCHIVE_LIST_FUNCTION_ELEMENT_COUNT = 91
NAME_TO_MAKE_ARCHIVE_LIST_FUNCTION_ELEMENT_SIZE = 0x8

GALAXY_UNLOCK_TABLE_START_ADDRESS = 0x8053c800
GALAXY_UNLOCK_TABLE_END_ADDRESS = 0x8053d520

GAME_EVENT_FLAG_TABLE_START_ADDRESS = 0x8053b320
GAME_EVENT_FLAG_TABLE_ELEMENT_COUNT = 188
GAME_EVENT_FLAG_TABLE_ELEMENT_SIZE = 0x14

CREATE_NAME_OBJECT_MINIATURE_GALAXY_FUNCTION_START_ADDRESS = 0x8026a8cc
CREATE_NAME_OBJECT_SURPRISED_GALAXY_FUNCTION_START_ADDRESS = 0x8026a90c
STRING_ADDRESS_MINISURPRISEDGALAXY = 0x8059838c

ASTRO_DOME_ARRAY_ADDRESS = 0x8057a9e0
ASTRO_DOME_SKY_ARRAY_ADDRESS = 0x8057aa24
ASTRO_DOME_ENTRANCE_ARRAY_ADDRESS = 0x8057aad4
ASTRO_STAR_PLATE_ARRAY_ADDRESS = 0x8057ab70

GATEWAY_ENTRANCE_ADDRESS: int = 0x8001f024
GATEWAY_EXIT_ADDRESS: int = 0x803bb2fc

class GalaxyUnlockTableFieldNames(StrEnum):
    NAME = "name"
    MAP_PANE_NAME = "MapPaneName"
    OPEN_CONDITION0 = "OpenCondition0"
    OPEN_CONDITION1 = "OpenCondition1"
    OPEN_CONDITION2 = "OpenCondition2"
    POWER_STAR_REQUIREMENT = "PowerStarNum"
    RETURN_DOME = "GrandGalaxyNo"

FILL_TYPE_TO_COLOUR_INDEX: dict[ItemClassification, int] = {
    ItemClassification.filler: PowerStarColorEnum.GREEN,
    ItemClassification.progression: PowerStarColorEnum.YELLOW,
    ItemClassification.useful: PowerStarColorEnum.BLUE,
    ItemClassification.trap: PowerStarColorEnum.RED,
    ItemClassification.progression_deprioritized_skip_balancing: PowerStarColorEnum.YELLOW,
    ItemClassification.progression_skip_balancing: PowerStarColorEnum.YELLOW,
    ItemClassification.progression_deprioritized: PowerStarColorEnum.YELLOW
}

DEFAULT_LOCATIONS = {
    "Dome 1 First Orbit Galaxy": "Good Egg Galaxy",
    "Dome 1 Second Orbit Galaxy": "Honeyhive Galaxy",
    "Dome 1 Third Orbit Galaxy": "Loopdeeloop Galaxy",
    "Dome 1 Fourth Orbit Galaxy": "Flipswitch Galaxy",
    "Dome 1 Fifth Orbit Galaxy": "Bowser Jr.'s Robot Reactor",
    
    "Dome 2 First Orbit Galaxy": "Space Junk Galaxy",
    "Dome 2 Second Orbit Galaxy": "Rolling Green Galaxy",
    "Dome 2 Third Orbit Galaxy": "Battlerock Galaxy",
    "Dome 2 Fourth Orbit Galaxy": "Hurry-Scurry Galaxy",
    "Dome 2 Fifth Orbit Galaxy": "Bowser's Star Reactor",
    
    "Dome 3 First Orbit Galaxy": "Beach Bowl Galaxy",
    "Dome 3 Second Orbit Galaxy": "Bubble Breeze Galaxy",
    "Dome 3 Third Orbit Galaxy": "Ghostly Galaxy",
    "Dome 3 Fourth Orbit Galaxy": "Buoy Base Galaxy",
    "Dome 3 Fifth Orbit Galaxy": "Bowser Jr.'s Airship Armada",
    
    "Dome 4 First Orbit Galaxy": "Gusty Garden Galaxy",
    "Dome 4 Second Orbit Galaxy": "Freezeflame Galaxy",
    "Dome 4 Third Orbit Galaxy": "Dusty Dune Galaxy",
    "Dome 4 Fourth Orbit Galaxy": "Honeyclimb Galaxy",
    "Dome 4 Fifth Orbit Galaxy": "Bowser's Dark Matter Plant",
    
    "Dome 5 First Orbit Galaxy": "Gold Leaf Galaxy",
    "Dome 5 Second Orbit Galaxy": "Sea Slide Galaxy",
    "Dome 5 Third Orbit Galaxy": "Toy Time Galaxy",
    "Dome 5 Fourth Orbit Galaxy": "Bonefin Galaxy",
    "Dome 5 Fifth Orbit Galaxy": "Bowser Jr.'s Lava Reactor",
    
    "Dome 6 First Orbit Galaxy": "Deep Dark Galaxy",
    "Dome 6 Second Orbit Galaxy": "Dreadnought Galaxy",
    "Dome 6 Third Orbit Galaxy": "Matter Splatter Galaxy",
    "Dome 6 Fourth Orbit Galaxy": "Melty Molten Galaxy",

    "Sweet Sweet Hungry Luma": "Sweet Sweet Galaxy",
    "Sling Pod Hungry Luma": "Sling Pod Galaxy",
    "Drip Drop Hungry Luma": "Drip Drop Galaxy",
    "Bigmouth Hungry Luma": "Bigmouth Galaxy",
    "Sand Spiral Hungry Luma": "Sand Spiral Galaxy",
    "Snow Cap Hungry Luma": "Snow Cap Galaxy",
    "Boo's Boneyard Hungry Luma": "Boo's Boneyard Galaxy",

    "Gateway": "Gateway Galaxy",
    
    "Rolling Gizmo Launch Star": "Rolling Gizmo Galaxy",
    "Loopdeeswoop Launch Star": "Loopdeeswoop Galaxy",
    "Bubble Blast Launch Star": "Bubble Blast Galaxy",
}

ORBIT_CONVERTER: dict[str, int] = {
    "First": 1,
    "Second": 2,
    "Third": 3,
    "Fourth": 4,
    "Fifth": 5,
}

LUMA_CONVERTER: dict[str, tuple[int, int]] = {
    "Sweet Sweet Galaxy": (0, -1),
    "Sling Pod Galaxy": (1, -1),
    "Drip Drop Galaxy": (2, -1),
    "Bigmouth Galaxy": (3, -1),
    "Sand Spiral Galaxy": (4, -1),
    "Snow Cap Galaxy": (5, -1),
    "Boo's Boneyard Galaxy": (6, -1),
    "Rolling Gizmo Galaxy": (-1, 0),
    "Loopdeeswoop Galaxy": (-1, 1),
    "Bubble Blast Galaxy": (-1, 2),
}
