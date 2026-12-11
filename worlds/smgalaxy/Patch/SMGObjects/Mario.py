import dataclasses
import reprlib

# BEHOLD THE GCLIB MONKEY PATCHES REQUIRED TO WORK
# If _recursive_repr is missing, alias the public one from reprlib
if not hasattr(dataclasses, '_recursive_repr'):
    dataclasses._recursive_repr = reprlib.recursive_repr

import gclib.bunfoe as bunfoe
import typing

def _safe_issubclass(cls, class_or_tuple):
    if not isinstance(cls, type):
        # Resolve ForwardRef, GenericAlias, or anything else
        if isinstance(cls, typing.ForwardRef):
            try:
                cls = cls._evaluate(vars(bunfoe), None, None)
            except Exception:
                return False
        elif isinstance(cls, str):
            cls = getattr(bunfoe, cls, None)
        else:
            # Could be a GenericAlias like list[int] — check origin
            origin = getattr(cls, '__origin__', None)
            if origin is not None:
                cls = origin
        if not isinstance(cls, type):
            return False
    return issubclass(cls, class_or_tuple)

bunfoe.issubclass = _safe_issubclass

from io import BytesIO
import logging

from gclib import texture_utils
from gclib.bti import BTI
from gclib.gx_enums import ImageFormat
from gclib.j3d import BDL

from PIL.Image import Image

from wiithon.formats.rarc import Rarc
from wiithon.formats.yaz0 import Yaz0

from ..extensions import SMGObject
from ...Constants.constants import COLOURS, PATCH_LOGGER
from ...Constants.patch_constants import MARIO_PATH, OLD_CAP_COLOUR, OLD_GLOVES_COLOUR, WHITE, MarioParts


logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

def lerp1(x: int | float, begin: int, end: int) -> int:
    return int(begin + (end - begin) * x)

def lerp(x: int | float, begin: tuple, end: tuple) -> tuple:
    return (lerp1(x, y, z) for y, z in zip(begin, end))

def distance(x: tuple, y: tuple) -> int:
    return sum([(i - j) ** 2 for i, j in zip(x, y)])

def paint_hat(old_colour: tuple[int, int, int], new_colour: tuple[int, int, int], *args) -> tuple[int, int, int]:
    distance_to_old = distance(old_colour, OLD_CAP_COLOUR)
    max_distance = distance(OLD_CAP_COLOUR, WHITE)

    return lerp(1 - distance_to_old / max_distance, old_colour, new_colour)

def paint_overalls(old_colour: tuple[int, int, int], new_colour: tuple[int, int, int], x, y, *args) -> tuple[int, int, int]:
    if x >= 128 and y >= 44:
        return old_colour
    return new_colour

def paint_shoes(old_colour: tuple[int, int, int], new_colour: tuple[int, int, int], x, y, *args) -> tuple[int, int, int]:
    if x < 192 or y < 108:
        return old_colour
    return new_colour

def paint_gloves(old_colour: tuple[int, int, int], new_colour: tuple[int, int, int], *args) -> tuple[int, int, int]:
    distance_to_old = distance(old_colour, OLD_GLOVES_COLOUR)
    max_distance = distance(OLD_GLOVES_COLOUR, WHITE)

    return lerp(distance_to_old / max_distance, old_colour, new_colour)

def paint_pixels(img: Image, colour: tuple[int, int, int], paint_callback) -> Image:
    pixels = img.load()
    width, height = img.size

    for x in range(width):
        for y in range(height):
            old_colour = (pixels[x, y][0], pixels[x, y][1], pixels[x, y][2])
            pixels[x, y] = (*paint_callback(old_colour, colour, x, y), 255)
    return img

class Mario(SMGObject):
    bdl: BDL
    arc_file: Rarc

    def __init__(self):
        super().__init__(MARIO_PATH)
        
        compressed_bytes = self.patcher.read_file(self.path)
        uncompressed_bytes = Yaz0.read(BytesIO(compressed_bytes)).data
        mario_arc = Rarc.read(BytesIO(uncompressed_bytes))

        self.bdl = BDL(BytesIO(mario_arc.get_file("mario.bdl").data))

        self.arc_file = Rarc.create_empty()

    def update(self):
        for texture_name in ["MarioCap.0", "MarioBody.0", "MarioHand"]:
            self.create_textures(texture_name)
        
        self.patcher.add_file("/Archipelago/Textures.arc", self.arc_file.get_bytes())
    
    def create_textures(self, texture_name: str) -> None:
        for colour_name, colour_value in COLOURS.items():
            match texture_name:
                case "MarioCap.0":
                    new_texture_name = "MarioCap"
                    callback = paint_hat
    
                case "MarioBody.0":
                    new_texture_name = "MarioBody"
                    callback = paint_overalls
    
                # case "MarioBody.0":
                #     new_texture_name = "MarioBody"
                #     callback = paint_shoes
    
                case "MarioHand":
                    new_texture_name = "MarioHand"
                    callback = paint_gloves
    
            bti = self.paint_texture(texture_name, callback, colour_value)
            self.arc_file.add_file(f"{new_texture_name}{colour_name}.bti", bti.data.getvalue())

    def paint_texture(self, texture_name: str, paint_callback, colour) -> BTI:
        bti = self.bdl.tex1.textures_by_name[texture_name][0]
        img = texture_utils.decode_image(bti.image_data, bti.palette_data,
                                        bti.image_format, bti.palette_format,
                                        bti.num_colors, bti.width, bti.height)

        bti.image_format = ImageFormat.CMPR
        bti.replace_image(paint_pixels(img, colour, paint_callback))
        bti.save_changes()

        return bti
