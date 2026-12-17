import copy
from dataclasses import dataclass
from io import BytesIO
from PIL import ImageOps

from gclib.j3d import BDL
from gclib.bti import BTI

from wiithon.formats.rarc import Rarc
from wiithon.formats.yaz0 import Yaz0

from ..extensions import SMGObject
from ...Constants.patch_constants import *
from ...Constants.constants import *


PADDING_STRING: str = "This is padding data to alignme"

def read_u8(stream: BytesIO) -> int:
    return int.from_bytes(stream.read(1), "big")

def read_u16(stream: BytesIO) -> int:
    return int.from_bytes(stream.read(2), "big")

def read_u32(stream: BytesIO) -> int:
    return int.from_bytes(stream.read(4), "big")

def write_u8(stream: BytesIO, value: int) -> None:
    stream.write(value.to_bytes(1))

def write_u16(stream: BytesIO, value: int) -> None:
    stream.write(value.to_bytes(2))

def write_u32(stream: BytesIO, value: int) -> None:
    stream.write(value.to_bytes(4))

def align(stream: BytesIO, alignment: int, pad_byte: bytes = b"\xFF") -> None:
    pos = stream.tell()
    new_pos = (pos + alignment - 1) & ~(alignment - 1)
    stream.write(pad_byte * (new_pos - pos))

def pad(stream: BytesIO, alignment: int, pad_string: str = PADDING_STRING) -> None:
    pos = stream.tell()
    new_pos = (pos + alignment - 1) & ~(alignment - 1)
    stream.write(pad_string[:new_pos-pos].encode())

def string(stream: BytesIO) -> str:
    out = b''
    while True:
        char = stream.read(1)
        if char == b'\x00':
            break
        out += char
    return out.decode()

class LoopMode(IntEnum):
    ONCE = 0
    ONCE_AND_RESET = 1
    REPEAT = 2
    MIRRORED_ONCE = 3
    MIRRORED_REPEAT = 4

@dataclass
class KeyFrame:
    material_name: str
    map_index: int
    texture_indices: list[int]

class BTP:
    def __init__(self):
        self.loop_mode: LoopMode = LoopMode.ONCE
        self.animation_length: int = 0
        self.key_frames: list[KeyFrame] = []
        self.remap_table: bytes = b''
        
    @classmethod
    def read(cls, stream: BytesIO) -> "BTP":
        obj = cls()
        stream.read(0x28)

        obj.loop_mode = read_u8(stream)
        read_u8(stream)
        obj.animation_length = read_u16(stream)
        key_frame_count = read_u16(stream)
        texture_index_count = read_u16(stream) # Unused

        key_frame_data_offset = read_u32(stream)
        texture_index_offset = read_u32(stream)
        remap_table_offset = read_u32(stream)
        string_table_offset = read_u32(stream)

        # Names
        stream.seek(0x20 + string_table_offset)
        string_count = read_u16(stream)
        stream.read(2)

        string_offsets: list[int] = []
        for string_index in range(string_count):
            stream.read(2) # Hash
            string_offsets.append(read_u16(stream))

        material_names: list[str] = []
        for string_offset in string_offsets:
            stream.seek(0x20 + string_table_offset + string_offset)
            material_names.append(string(stream))

        # Keyframes
        stream.seek(key_frame_data_offset + 0x20)
        for key_frame in range(key_frame_count):
            material_name = material_names[key_frame]

            stream.seek(0x20 + key_frame_data_offset + 0x8 * key_frame)
            texture_count = read_u16(stream)
            first_index = read_u16(stream)
            map_index = read_u8(stream)

            texture_indices: list[int] = []
            stream.seek(0x20 + texture_index_offset + 0x2 * first_index)
            for index_offset in range(texture_count):
                texture_indices.append(read_u16(stream))

            obj.key_frames.append(KeyFrame(material_name, map_index, texture_indices))

        stream.seek(remap_table_offset + 0x20)
        obj.remap_table = stream.read(string_table_offset - remap_table_offset)

        return obj

    def write(self, stream: BytesIO) -> None:
        # File Header
        stream.write(b'J3D1btp1')
        write_u32(stream, 0) # Write file size later
        write_u32(stream, 1) # Section count
        stream.write(b'\xFF' * 0x10)

        # Section Header
        stream.write(b'TPT1')
        write_u32(stream, 0) # Write section size later
        write_u8(stream, self.loop_mode)
        stream.write(b"\xFF")
        write_u16(stream, self.animation_length)
        write_u16(stream, len(self.key_frames))
        write_u16(stream, sum([len(key_frame.texture_indices) for key_frame in self.key_frames]))
        write_u32(stream, 0) # Write key frame data offset later
        write_u32(stream, 0) # Write texture index data offset later
        write_u32(stream, 0) # Write remap table offset later
        write_u32(stream, 0) # Write string table offset later

        # Actual data
        texture_index_count = 0

        key_frame_offset = stream.tell()
        for key_frame in self.key_frames:
            write_u16(stream, len(key_frame.texture_indices))
            write_u16(stream, texture_index_count)
            write_u8(stream, key_frame.map_index)
            align(stream, 0x4)

            texture_index_count += len(key_frame.texture_indices)

        texture_index_offset = stream.tell()
        for key_frame in self.key_frames:
            for texture_index in key_frame.texture_indices:
                write_u16(stream, texture_index)
            align(stream, 0x4)

        remap_table_offset = stream.tell()
        stream.write(self.remap_table)
        pad(stream, 0x4)

        string_table_offset = stream.tell()
        material_names = [key_frame.material_name for key_frame in self.key_frames]
        write_u16(stream, len(material_names))
        align(stream, 0x4)

        def hash(string: str) -> int:
            out = 0
            for char in string.encode():
                out *= 3
                out += char

            return out & 0xFFFF

        offset: int = 4 + len(material_names) * 4
        for name in material_names:
            write_u16(stream, hash(name))
            write_u16(stream, offset)

            offset += len(name) + 1

        for name in material_names:
            stream.write(name.encode() + b'\x00')

        pad(stream, 0x20)

        file_size = stream.tell()
        stream.seek(0x8)
        write_u32(stream, file_size)

        stream.seek(0x24)
        write_u32(stream, file_size - 0x20)

        stream.seek(0x30)
        write_u32(stream, key_frame_offset - 0x20)
        write_u32(stream, texture_index_offset - 0x20)
        write_u32(stream, remap_table_offset - 0x20)
        write_u32(stream, string_table_offset - 0x20)

class SuperBDL(BDL):
    @classmethod
    def read(cls, stream: BytesIO) -> "SuperBDL":
        obj = cls()
        obj.data = stream
        BDL.read(obj)
        return obj

    def write(self, stream: BytesIO) -> None:
        stream.write(self.data.getvalue())

def replace_colour(texture: BTI, colour: tuple):
    img = texture.render()
    gray = ImageOps.grayscale(img)
    coloured_img = ImageOps.colorize(gray, black=(165, 69, 0), white=colour).convert("RGBA")
    coloured_img.putalpha(img.getchannel("A"))
    texture.replace_image(coloured_img)

class PowerStar(SMGObject):
    def __init__(self):
        super().__init__(POWER_STAR_PATH)

    def update(self):
        new_colours: list[tuple] = [COLOUR_FILLER, COLOUR_PROGRESSION, COLOUR_USEFUL, COLOUR_TRAP]

        bdl: SuperBDL
        with self.patcher.edit_as(self.path + "/powerstar.bdl", SuperBDL) as bdl:
            # Create new textures with new colours
            for colour in new_colours:
                base_texture = copy.deepcopy(bdl.tex1.textures[1])
                replace_colour(base_texture, colour)
                bdl.tex1.textures.append(base_texture)
                bdl.tex1.texture_names.append(f"PowerStar.{bdl.tex1.num_textures - 3}")
                bdl.tex1.num_textures += 1

            # Edit the texture headers such that they point to the right data
            seen_textures: dict[str, int] = {}
            texture_offset = bdl.tex1.num_textures * 0x20
            for i, texture in enumerate(bdl.tex1.textures):
                texture.header_offset = (i + 1) * 0x20
                texture.palette_data_offset = (bdl.tex1.num_textures - i) * 0x20

                # Reuse offsets if already seen
                texture_name = bdl.tex1.texture_names[i]
                if texture_name in seen_textures.keys():
                    texture.image_data_offset = seen_textures[texture_name]
                else:
                    texture.image_data_offset = texture_offset
                    seen_textures[texture_name] = texture_offset
                    texture_offset += len(texture.image_data.getvalue()) - 0x20

            bdl.save()

            # Manually write the header data
            offset = 0x20
            for chunk in bdl.chunks:
                if chunk.magic == "TEX1":
                    break
                offset += chunk.size

            for texture in bdl.tex1.textures:
                offset += 0x20
                bdl.data.seek(offset)
                header_data = texture.data.getvalue()[texture.header_offset:texture.header_offset+0x20]
                bdl.data.write(header_data)

        colour_indices: list[int] = []
        seen_powerstar_textures: list[str] = []
        for i, texture_name in enumerate(bdl.tex1.texture_names):
            if texture_name in seen_powerstar_textures or not texture_name.startswith("PowerStar"):
                continue

            colour_indices.append(i)
            seen_powerstar_textures.append(texture_name)

        btp: BTP
        with self.patcher.edit_as(self.path + "/powerstar.btp", BTP) as btp:
            btp.animation_length = len(colour_indices) + 1
            btp.key_frames = [KeyFrame("FooMat", 0, colour_indices + [colour_indices[-1]] * 2),
                              KeyFrame("Empty", 0, colour_indices + [colour_indices[-1]] * 2)]
