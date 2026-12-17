from io import BytesIO

from wiithon.ppc import instructions as PPC
from wiithon.formats.dol import DOL

from worlds.smgalaxy.Constants.constants import DEFAULT_DEATHLINK_COOLDOWN

from worlds.smgalaxy.Constants.constants import DEFAULT_DEATHLINK_COOLDOWN


from .extensions import SMGObject, SMGDOLObject, Pointer
from .SMGDolObjects.NameObjFactory import NameObjFactory
from .SMGDolObjects.GalaxyUnlockTable import GalaxyUnlockTable
from .SMGDolObjects.GameEventFlagTable import GameEventFlagTable
from ..Constants.Names.item_names import POWER, GRAND, GREEN
from ..Constants.patch_constants import *
from ..Constants.ram_constants import DEATHTIMER, FORCEDEATH, GAMESYSTEM, LUMAGALAXY, STARCOLOUR, GREENGALAXY, ISDEAD, DEATHLINK, SLOTNAME, STATIC_VARIABLE_OFFSETS, STATIC_VARIABLES_POINTER
from ..SMGOptions import ObservatoryLumaCounts
from ..locations import all_location_table
from ..regions import region_list, galaxies_list

class SMGDOL(SMGObject):
    data: BytesIO
    custom_section_size: int = 0x1000
    custom_section_address: int

    objects: dict[str, SMGDOLObject]

    write_pointer: int

    def __init__(self, dol: DOL):
        super().__init__(None)
        self.dol: DOL = dol
        return
        Pointer.dol = self.dol
        SMGDOLObject.dol = self.dol

        self.objects = {
            "NameObjectFactory": NameObjFactory(),
            "GalaxyUnlockTable": GalaxyUnlockTable(),
            "GameEventFlagTable": GameEventFlagTable()
        }

        size, addrs = self.dol.inject_above_arena([PPC.nop() * int(self.custom_section_size/4)])
        self.custom_section_address = addrs[0]

        print(f"Injected custom section at: {hex(self.custom_section_address)}")

        self.dol.write_at(STATIC_VARIABLES_POINTER, self.custom_section_address.to_bytes(4))

        # Align to 4 bytes
        variable_space = (STATIC_VARIABLE_OFFSETS["End"] + 0x3) & ~0x3

        # Clear out the space
        self.dol.write_at(self.custom_section_address, bytes(variable_space))

        print(f"Functions starting at: {hex(self.custom_section_address + variable_space)}")

        # Hook to custom function
        self.write_pointer = 0x803995c0
        self.write_instruction(PPC.b(self.custom_section_address + variable_space, self.write_pointer))

        # Setup custom function
        self.write_pointer = self.custom_section_address + variable_space
        self.write_instruction(PPC.stwu(1, -0x100, 1))
        self.write_instruction(PPC.mflr(0))
        self.write_instruction(PPC.stw(0, 0x104, 1))
        self.write_instruction(PPC.bl(0x805174fc, self.write_pointer))
        self.write_instruction(PPC.bl(0x80399af0, self.write_pointer))

        self.setup_register()

        # Custom functions to run every frame
        self.deathlink()
        
        # Return from custom function
        self.write_pointer = self.custom_section_address + self.custom_section_size - 5 * 0x4 - variable_space
        self.write_instruction(PPC.bl(0x80517548, self.write_pointer))
        self.write_instruction(PPC.lwz(0, 0x104, 1))
        self.write_instruction(PPC.mtlr(0))
        self.write_instruction(PPC.addi(1, 1, 0x100))
        self.write_instruction(PPC.blr())

    def write_instruction(self, instruction_bytes: bytes, address: int = None) -> None:
        if address is not None:
            self.write_pointer = address

        self.dol.write_at(self.write_pointer, instruction_bytes)
        self.write_pointer += 4

    def write_nop(self, count: int, address: int = None) -> None:
        for _ in range(count):
            self.write_instruction(PPC.nop(), address)

    def get_upper_and_lower_unsigned(self, address: int) -> tuple[int, int]:
        return (address & 0xFFFF0000) >> 16, address & 0x0000FFFF

    def get_upper_and_lower_signed(self, address: int) -> tuple[int, int]:
        if address & 0x0000FFFF >= 0x8000:
            return ((address & 0xFFFF0000) >> 16) + 1, (address & 0x0000FFFF) - 0x10000
        return (address & 0xFFFF0000) >> 16, address & 0x0000FFFF

    def setup_register(self):
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS["Start"])
        self.write_instruction(PPC.lis(31, upper))
        self.write_instruction(PPC.addi(31, 31, lower))

    def deathlink(self):
        ##################
        ### SEND DEATH ###
        ##################
        # Skip if death was sent by us and decrement the timer
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 4 * 0x4, self.write_pointer))
        self.write_instruction(PPC.addi(3, 3, -1))
        self.write_instruction(PPC.sth(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))
        self.write_instruction(PPC.b(self.write_pointer + 29 * 0x4, self.write_pointer))

        # Get scene if it exists
        upper, lower = self.get_upper_and_lower_signed(GAMESYSTEM)
        self.write_instruction(PPC.lis(3, upper))
        self.write_instruction(PPC.addi(3, 3, lower))
        self.write_instruction(PPC.lwz(3, 0, 3))
        self.write_instruction(PPC.lwz(3, 0x24, 3))
        self.write_instruction(PPC.lwz(3, 0xAC, 3))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 22 * 0x4, self.write_pointer))

        # Get scene object holder if it exists
        self.write_instruction(PPC.lwz(3, 0x10, 3))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 19 * 0x4, self.write_pointer))

        # Get mario holder if exists
        self.write_instruction(PPC.bl(0x802e1528, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 16 * 0x4, self.write_pointer))

        # Get mario actor if exists
        self.write_instruction(PPC.bl(0x802e1520, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 13 * 0x4, self.write_pointer))

        # Get scene wipe if it exists
        self.write_instruction(PPC.bl(0x8037ed70, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 10 * 0x4, self.write_pointer))

        # Skip if scene wipe is open (game over)
        self.write_instruction(PPC.bl(0x803f7024, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 7 * 0x4, self.write_pointer))

        # Is mario dead
        self.write_instruction(PPC.bl(0x803f1ea4, self.write_pointer))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS[ISDEAD], 31))

        # Set timer if mario is dead
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 3 * 0x4, self.write_pointer))
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS[DEATHTIMER], 31))
        self.write_instruction(PPC.sth(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))

        #####################
        ### RECEIVE DEATH ###
        #####################
        # Get scene if it exists
        upper, lower = self.get_upper_and_lower_signed(GAMESYSTEM)
        self.write_instruction(PPC.lis(3, upper))
        self.write_instruction(PPC.addi(3, 3, lower))
        self.write_instruction(PPC.lwz(3, 0, 3))
        self.write_instruction(PPC.lwz(3, 0x24, 3))
        self.write_instruction(PPC.lwz(3, 0xAC, 3))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 15 * 0x4, self.write_pointer))

        # Get scene object holder if it exists
        self.write_instruction(PPC.lwz(3, 0x10, 3))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 12 * 0x4, self.write_pointer))

        # Get mario holder if exists
        self.write_instruction(PPC.bl(0x802e1528, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 9 * 0x4, self.write_pointer))

        # Get mario actor if exists
        self.write_instruction(PPC.bl(0x802e1520, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 6 * 0x4, self.write_pointer))

        # Get mario if exists
        self.write_instruction(PPC.lwz(3, 0x230, 3))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 3 * 0x4, self.write_pointer))

        # Is input disabled
        self.write_instruction(PPC.bl(0x802e98b8, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))

        # Write value
        self.write_instruction(PPC.li(3, 1))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.srwi(30, 3, 5))

        # Determine if the game can be paused
        upper, lower = self.get_upper_and_lower_signed(GAMESYSTEM)
        self.write_instruction(PPC.lis(3, upper))
        self.write_instruction(PPC.addi(3, 3, lower))
        self.write_instruction(PPC.lwz(3, 0, 3))
        self.write_instruction(PPC.lwz(3, 0x24, 3))
        self.write_instruction(PPC.lwz(3, 0xAC, 3))

        # Skip if scene isn't set yet
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 3 * 0x4, self.write_pointer))

        # Can pause
        self.write_instruction(PPC.bl(0x8033f384, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))

        # AND mario controllable and game can be paused, write to r30
        self.write_instruction(PPC.and_(30, 3, 30))

        # Add one to the kill count if deathlink received and reset
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS[DEATHLINK], 31))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 6 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS[DEATHLINK], 31))
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.addi(3, 3, 1))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))

        # Kill mario if forced
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS[FORCEDEATH], 31))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 4 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS[FORCEDEATH], 31))
        self.write_instruction(PPC.b(self.write_pointer + 13 * 0x4, self.write_pointer))

        # Skip if death count is less than 1
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 13 * 0x4, self.write_pointer))

        # Skip if death was recently sent
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))
        self.write_instruction(PPC.cmpi(0, 3, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 9 * 0x4, self.write_pointer))

        # Skip if mario is not killable
        self.write_instruction(PPC.cmpi(0, 30, 0))
        self.write_instruction(PPC.bc(12, 2, self.write_pointer + 7 * 0x4, self.write_pointer))

        # Kill mario, set cooldown timer and decrement death count
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.addi(3, 3, -1))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS[DEATHTIMER], 31))
        self.write_instruction(PPC.sth(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))

        # Is mario dead
        self.write_instruction(PPC.mr(3, 29))
        self.write_instruction(PPC.bl(0x803f1ea4, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))

        # Write death value
        self.write_instruction(PPC.li(3, 0))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS[ISDEAD], 31))

        #####################
        ### RECEIVE DEATH ###
        #####################
        # Skip if mario doesn't exist
        self.write_instruction(PPC.bl(0x803f32b8, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 11 * 0x4, self.write_pointer))

        # Is mario controllable
        self.write_instruction(PPC.bl(0x80304204, self.write_pointer))
        self.write_instruction(PPC.mr(29, 3))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.srwi(3, 3, 5))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 4 * 0x4, self.write_pointer))
        self.write_instruction(PPC.lwz(3, 0x230, 29))
        self.write_instruction(PPC.bl(0x802e98b8, self.write_pointer))

        # Write value to r30 (invert if disabled, 0 if doesn't exist)
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 1))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.srwi(30, 3, 5))

        # Determine if the game can be paused
        upper, lower = self.get_upper_and_lower_signed(GAMESYSTEM)
        self.write_instruction(PPC.lis(3, upper))
        self.write_instruction(PPC.addi(3, 3, lower))
        self.write_instruction(PPC.lwz(3, 0, 3))
        self.write_instruction(PPC.lwz(3, 0x24, 3))
        self.write_instruction(PPC.lwz(3, 0xAC, 3))

        # Skip if scene isn't set yet
        self.write_instruction(PPC.mr(29, 3))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.srwi(3, 3, 5))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 4 * 0x4, self.write_pointer))
        self.write_instruction(PPC.mr(3, 29))
        self.write_instruction(PPC.bl(0x8033f384, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))

        # AND mario controllable and game can be paused, write to r30
        self.write_instruction(PPC.and_(30, 3, 30))

        # Add one to the kill count if deathlink received and reset
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS[DEATHLINK], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 6 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS[DEATHLINK], 31))
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.addi(3, 3, 1))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))

        # Kill mario if forced
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS[FORCEDEATH], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 13 * 0x4, self.write_pointer))

        # Skip if death count is less than 1
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 13 * 0x4, self.write_pointer))

        # Skip if death was recently sent
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))
        self.write_instruction(PPC.cmpi(0, 3, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.b(self.write_pointer + 9 * 0x4, self.write_pointer))

        # Skip if mario is not killable
        self.write_instruction(PPC.cmpi(0, 30, 1))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 7 * 0x4, self.write_pointer))

        # Kill mario, set cooldown timer and decrement death count
        self.write_instruction(PPC.lbz(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.addi(3, 3, -1))
        self.write_instruction(PPC.stb(3, STATIC_VARIABLE_OFFSETS["Death count"], 31))
        self.write_instruction(PPC.lhz(3, STATIC_VARIABLE_OFFSETS[DEATHTIMER], 31))
        self.write_instruction(PPC.sth(3, STATIC_VARIABLE_OFFSETS["Death cooldown"], 31))
        self.write_instruction(PPC.bl(0x803f1e74, self.write_pointer))

    def skip_opening(self):
        #######################################################
        # Skip opening cutscene and go immediately to gateway #
        #######################################################
        # Let powerstarlist load all galaxies (to avoid crash)
        self.write_instruction(PPC.nop(), 0x80379248)

        # Properly calculate the observatory scenario
        self.write_instruction(PPC.li(3, 2), 0x803bbb78)
        self.write_instruction(PPC.bl(0x803af884, self.write_pointer))
        self.write_instruction(PPC.cmpi(0, 3, 1))

        # Overwrite flag type 5
        self.write_instruction(PPC.lbz(3, 0x7, 30), 0x803b38cc)
        self.write_instruction(PPC.bl(0x803af884, self.write_pointer))
        self.write_nop(1)

    def set_swing_permission(self):
        ########################
        # Set swing permission #
        ########################
        self.write_instruction(PPC.li(3, 1), 0x803b55b0)

    def manipulate_miniature_orbit(self):
        #######################################
        # Miniature galaxy orbit manipulation #
        #######################################
        # Get obj_arg0 from miniature galaxy
        self.write_instruction(PPC.lwz(3, 0x8C, 31), 0x80200758)
        self.write_instruction(PPC.rlwinm(3, 3, 16, 0x10, 0x1F))

    def overwrite_koopa_loading(self):
        self.write_instruction(PPC.li(30, 1), 0x801ffc90)

    def manipulate_arg0_loading(self):
        self.write_instruction(PPC.lhz(0, 0x8E, 3), 0x801feda8)
        self.write_instruction(PPC.lhz(30, 0x10, 1), 0x801feee0)
        self.write_instruction(PPC.lhz(0, 0x8E, 3), 0x801ff338)
        self.write_instruction(PPC.lhz(0, 0x8E, 31), 0x801ff4c8)
        self.write_instruction(PPC.lhz(0, 0x8E, 29), 0x801ff8d8)
        self.write_instruction(PPC.lhz(0, 0x8E, 29), 0x801ff940)
        self.write_instruction(PPC.lhz(0, 0x8E, 31), 0x801ff9b0)
        self.write_instruction(PPC.lhz(0, 0x8E, 31), 0x801ffa60)
        self.write_instruction(PPC.lhz(0, 0x8E, 3), 0x801ffc44)

    def manipulate_star_loading(self, hide: bool):
        ################################
        # Scenario select star loading #
        ################################
        # Calculate normal scenario count to be equal to the scenario count
        self.write_instruction(PPC.stw(3, 0, 29), 0x8037da1c)
        self.write_nop(2)

        # Calculate special scenario count to be equal to the total count minus normal count
        self.write_instruction(PPC.stw(0, 0x0, 28), 0x8037da70)
        self.write_nop(1)
        self.write_instruction(PPC.li(3, 0))

        # Calculate if star is collected
        self.write_instruction(PPC.addi(3, 30, 1), 0x8037daf8)
        self.write_instruction(PPC.bl(0x803cc8e0, self.write_pointer))

        if not hide:
            # Appear the normal star as collected if actually collected
            self.write_instruction(PPC.mr(6, 3))
            self.write_nop(1)
        else:
            # Appear the normal star as "uncollected" only if collected
            self.write_instruction(PPC.cntlzw(6, 3))
            self.write_instruction(PPC.rlwinm(6, 6, 27, 0x1F, 0x1F))
        self.write_instruction(PPC.b(self.write_pointer + 5 * 0x4, self.write_pointer))

        self.write_pointer = 0x8037db58
        if not hide:
            # Appear the special star as collected if actually collected
            self.write_instruction(PPC.mr(6, 3))
            self.write_nop(1)
        else:
            # Appear the special star as "uncollected" only if collected
            self.write_instruction(PPC.cntlzw(6, 3))
            self.write_instruction(PPC.rlwinm(6, 6, 27, 0x1F, 0x1F))
        self.write_nop(1, 0x8037db68)
        self.write_nop(1, 0x8037db74)

        # Skip showing the "New" tag
        self.write_instruction(PPC.li(3, 1), 0x8037cbf4)

    def read_star_count(self):
        #######################################
        # Read star count from memory address #
        #######################################
        # Load upper 2 bytes of memory pointer (0x8000)
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[POWER])
        self.write_instruction(PPC.lis(3, upper), 0x803b10fc)

        # Load lower 2 bytes of memory pointer (0x1880), and load the byte at 0x80001880 into r3
        self.write_instruction(PPC.lbz(3, lower, 3))

        # Skip the rest of the normal function
        self.write_instruction(PPC.b(0x803b113c, self.write_pointer))

    def custom_powerstar_colour_loading(self):
        ###################################
        # Custom powerstar colour loading #
        ###################################
        upper, lower = self.get_upper_and_lower_unsigned(self.custom_section_address + STATIC_VARIABLE_OFFSETS[STARCOLOUR])
        self.write_instruction(PPC.stw(31, 0xC, 1), 0x8020f26c)
        self.write_instruction(PPC.addi(31, 3, -0x1))
        self.write_instruction(PPC.bl(0x803f5ab8, self.write_pointer))
        self.write_instruction(PPC.mr(4, 3))
        self.write_instruction(PPC.bl(0x803b0544, self.write_pointer))
        self.write_instruction(PPC.lwz(3, 0xC, 3))
        self.write_instruction(PPC.bl(0x803b1390, self.write_pointer))
        self.write_instruction(PPC.mulli(3, 3, 0x8))
        self.write_instruction(PPC.lis(4, upper))
        self.write_instruction(PPC.ori(4, 4, lower))
        self.write_instruction(PPC.add(3, 3, 4))
        self.write_instruction(PPC.lbzx(3, 3, 31))
        self.write_instruction(PPC.lwz(31, 0xC, 1))
        self.write_instruction(PPC.lwz(0, 0x14, 1))

    def custom_grandstar_count(self):
        ##################################
        # Custom grandstar count loading #
        ##################################
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[GRAND])
        self.write_instruction(PPC.lis(3, upper), 0x803b1d08)
        self.write_instruction(PPC.lbz(3, lower, 3))
        self.write_instruction(PPC.addi(4, 4, -0x1))
        self.write_instruction(PPC.cmp(0, 3, 4))
        self.write_instruction(PPC.bc(12, 0, self.write_pointer + 3 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 1))
        self.write_instruction(PPC.b(self.write_pointer + 2 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(3, 0))
        self.write_instruction(PPC.b(self.write_pointer + 3 * 0x4, self.write_pointer))
        self.write_instruction(PPC.li(4, 0x1))
        self.write_instruction(PPC.b(0x803b1d08, self.write_pointer))
        self.write_nop(8)

    def show_bros_button(self):
        #################################################
        # Show the bros button to select Mario or Luigi #
        #################################################
        self.write_instruction(PPC.li(3, 1), 0x8017cd70)

    def custom_green_star_count(self):
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[GREEN])
        self.write_instruction(PPC.lis(3, upper), 0x803ccaa0)
        self.write_instruction(PPC.lbz(3, lower, 3))

    def initialise_star_colours(self, locations: dict):
        star_colour_address = self.custom_section_address + STATIC_VARIABLE_OFFSETS[STARCOLOUR]

        for location, data in locations.items():
            scenario = all_location_table[location].game_address

            if scenario == None:
                continue

            in_game_name = region_list[all_location_table[location].region].in_game_name

            for galaxy in galaxies_list:
                region = region_list[galaxy]
                if in_game_name == region.in_game_name:
                    galaxy_offset = region.region_offset * 2
                    break

            # TODO review this at a later point.
            classification = ItemClassification[str(data["classification"]).split("|")[0]]
            self.dol.write_at(star_colour_address + galaxy_offset + scenario, FILL_TYPE_TO_COLOUR_INDEX[classification].to_bytes())

    def overwrite_all_greens_launch_star(self):
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[GREEN])
        self.write_instruction(PPC.lis(3, upper), 0x803cd988)
        self.write_instruction(PPC.lbz(3, lower, 3))
        self.write_instruction(PPC.blr())

    def skip_return_demos(self):
        self.write_instruction(PPC.li(3, 1), 0x803bac74)

    def show_luma_with_dome(self):
        self.write_instruction(PPC.lwz(4, 0x1EC, 3), 0x80291c1c)
        self.write_instruction(PPC.b(0x803b1d2c, self.write_pointer))

    def fix_grandstar_bug(self):
        self.write_pointer = 0x803af764
        self.write_instruction(PPC.bl(0x803b2724, self.write_pointer))

    def always_show_luigi(self):
        self.write_instruction(PPC.li(3, 1), 0x8027676c)

    def update_instructions(self):
        self.skip_opening()
        self.set_swing_permission()
        self.manipulate_miniature_orbit()
        self.overwrite_koopa_loading()
        self.manipulate_arg0_loading()
        self.read_star_count()
        self.custom_powerstar_colour_loading()
        self.custom_grandstar_count()
        self.show_bros_button()
        self.overwrite_all_greens_launch_star()
        self.skip_return_demos()
        self.show_luma_with_dome()
        self.fix_grandstar_bug()
        self.always_show_luigi()

    def show_galaxy_star_counter(self):
        self.write_instruction(PPC.li(0, 0), 0x801ff4c8)

    def hide_galaxy_star_counter(self):
        self.write_instruction(PPC.li(0, 1), 0x801ff4c8)

    def hide_galaxy_silhouette(self):
        self.write_nop(1, 0x801feddc)
        self.write_instruction(PPC.li(0, 1), 0x801ff338)
        self.write_instruction(PPC.li(0, 1), 0x801ff8d8)
        self.write_instruction(PPC.li(0, 1), 0x801ff940)
        self.write_instruction(PPC.li(0, 1), 0x801ff9b0)
        self.write_instruction(PPC.li(0, 1), 0x801ffa60)

    def set_default_deathlink_timer(self):
        self.dol.write_at(self.custom_section_address + STATIC_VARIABLE_OFFSETS[DEATHTIMER], int.to_bytes(DEFAULT_DEATHLINK_COOLDOWN, 2))

    def update_luma_galaxies(self, luma_galaxies: list[GalaxyDestination], starbit_counts: dict[str, int]):
        assert len(luma_galaxies) == 7
        assert len(starbit_counts.values()) == 7

        luma_order: list[int] = [0, 1, 2, 5, 6, 3, 4]
        starbit_counts = {k: starbit_counts[k] for k in sorted(ObservatoryLumaCounts.valid_keys)}
        starbits = [list(starbit_counts.values())[i] for i in luma_order]

        for galaxy, starbit_count, i in zip(luma_galaxies, starbits, range(7)):
            address = self.custom_section_address + STATIC_VARIABLE_OFFSETS[LUMAGALAXY] + i * 0x20
            self.dol.write_at(address, galaxy.name.encode('utf-8'))
            self.dol.write_at(address + 30, int.to_bytes(starbit_count, 2))
        
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[LUMAGALAXY])
        # Overwrite getting galaxy name (and starbit count) from index
        self.write_instruction(PPC.lis(4, upper), 0x803b2dec)
        self.write_instruction(PPC.addi(4, 4, lower))
        self.write_instruction(PPC.slwi(3, 3, 5))
        self.write_instruction(PPC.add(3, 3, 4))
        self.write_instruction(PPC.lhz(4, 30, 3))
        self.write_instruction(PPC.blr())

        # Use the extra return for starbits
        self.write_instruction(PPC.mr(3, 4), 0x80291c50)

    def update_green_galaxies(self, green_galaxies: list[GalaxyDestination]):
        assert len(green_galaxies) == 3

        # Create the string pool in the allocated section
        strings: list[str] = ["AstroGalaxy_TicoCommon000"] + [galaxy.name for galaxy in green_galaxies] + ["PeachCastleFinalGalaxy", "unknown"]

        string_offsets: list[int] = [0]
        for string in strings[:-1]:
            string_offsets.append(len(string) + 1)

        offset = self.custom_section_address + STATIC_VARIABLE_OFFSETS[GREENGALAXY]
        for string, string_offset in zip(strings, string_offsets):
            offset += string_offset
            self.dol.write_at(offset, string.encode('utf-8'))

        # Write instructions to load from the new string pool instead
        upper, lower = self.get_upper_and_lower_signed(self.custom_section_address + STATIC_VARIABLE_OFFSETS[GREENGALAXY])
        self.write_instruction(PPC.lis(31, upper), 0x802935c8)
        self.write_instruction(PPC.addi(31, 31, lower), 0x802935d8)

        self.write_instruction(PPC.addi(0, 31, sum(string_offsets[:2])), 0x80293664) # Green Galaxy 1
        self.write_instruction(PPC.addi(0, 31, sum(string_offsets[:3])), 0x80293670) # Green Galaxy 2
        self.write_instruction(PPC.addi(0, 31, sum(string_offsets[:4])), 0x8029367c) # Green Galaxy 3
        self.write_instruction(PPC.addi(0, 31, sum(string_offsets[:5])), 0x80293688) # Grand Finale
        self.write_instruction(PPC.addi(0, 31, sum(string_offsets[:6])), 0x802936d0) # unknown (literally)

        self.override_green_name_check(self.custom_section_address + STATIC_VARIABLE_OFFSETS[GREENGALAXY] + sum(string_offsets[:5]))

    def override_green_name_check(self, string_address: int):
        # Return true unless name is "PeachCastleFinalGalaxy"
        upper, lower = self.get_upper_and_lower_signed(string_address)
        self.write_instruction(PPC.lis(3, upper), 0x803af64c)
        self.write_instruction(PPC.addi(3, 3, lower))
        self.write_instruction(PPC.mr(4, 6))
        self.write_instruction(PPC.bl(0x803fd4a0, self.write_pointer))
        self.write_instruction(PPC.cntlzw(3, 3))
        self.write_instruction(PPC.srwi(3, 3, 5))

    def write_slot_name(self, slot_name: str):
        self.dol.write_at(self.custom_section_address + STATIC_VARIABLE_OFFSETS[SLOTNAME], slot_name.encode('utf-8'))

    def update(self, dome_galaxies: list[GalaxyDestination], luma_galaxies: list[GalaxyDestination], dome_shuffle: dict[int, int], star_requirements: dict[str, int],
               locations: dict, show_galaxies: int, slot_name: str, hide_star_colours: bool, starbit_counts: dict[str, int], goal_count: int):
        for object_name, object in self.objects.items():
            print(f"Updating {object_name}")

            object.update(miniature_galaxy_names=[galaxy.name for galaxy in dome_galaxies],
                          surprised_galaxy_names=[galaxy.name for galaxy in luma_galaxies],
                          dome_shuffle=dome_shuffle,
                          dome_galaxies=dome_galaxies,
                          star_requirements=star_requirements,
                          goal_count=goal_count)

        self.initialise_star_colours(locations)

        self.update_instructions()

        if show_galaxies == 0:
            self.show_galaxy_star_counter()
        elif show_galaxies == 2:
            self.hide_galaxy_star_counter()
            self.hide_galaxy_silhouette()

        self.manipulate_star_loading(hide_star_colours)

        self.update_luma_galaxies([galaxy for galaxy in luma_galaxies if galaxy.dome_index != None], starbit_counts)
        self.update_green_galaxies([galaxy for galaxy in luma_galaxies if galaxy.orbit_index != None])

        self.set_default_deathlink_timer()
        self.write_slot_name(slot_name)
