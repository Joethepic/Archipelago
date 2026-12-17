from abc import abstractmethod
from io import BytesIO
import json
import logging
from typing import ClassVar
import zipfile

from wiithon.formats.bcsv import BCSV, BCSVField, calculate_field_hash, BCSVType, BCSVEntry
from wiithon.formats.rarc import Rarc

from BaseClasses import ItemClassification
import Utils
from ..extensions import SMGObject
from ...Constants.constants import AP_WORLD_VERSION_NAME, CLIENT_VERSION, GAME_NAME, PATCH_LOGGER
from ...Constants.patch_constants import DEFAULT_LOCATIONS, LUMA_CONVERTER, ORBIT_CONVERTER, PATCH_FILE_PATH, DestinationType, GalaxyDestination, GalaxyType
from ...locations import all_location_table
from ...regions import major_galaxy_list_ign, minor_galaxy_list_ign, boss_galaxy_list_ign, specials_galaxy_list_ign, region_list, galaxies_list_ign

logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

keys = ["name", "new_name", "type", "unlock", "radius", "angle", "value",
        "address", "port", "pink_index", "green_index", "old_index", "new_index",
        "body_part", "colour", "requirement", "stage_name",
        "scenario_1", "scenario_2", "scenario_3", "scenario_4", "scenario_5", "scenario_6", "scenario_7", "scenario_8"]
hash_dict = {key: calculate_field_hash(key) for key in keys}

FULL_MASK = 0xFFFFFFFF

class PatchObject(SMGObject):
    arc_file: ClassVar[Rarc]

    def __init__(self):
        super().__init__(PATCH_FILE_PATH)

    @abstractmethod
    def create(self, **kwargs) -> BCSV:
        ...

    def update(self, **kwargs):
        bcsv: BCSV = self.create(**kwargs)

        stream = BytesIO()
        bcsv.write(stream)

        self.arc_file.add_file(f"Patch/{self.__class__.__name__}.bcsv", stream.getvalue())

class Domes(PatchObject):
    def create(self, galaxy_shuffle: list[GalaxyDestination], requirements: dict[int, dict[int, int]], goal_count: int, **kwargs) -> BCSV:
        fields: list[BCSVField] = [
            BCSVField(hash_dict["name"], FULL_MASK, 16, 0, BCSVType.STRING_OFFSET),
            BCSVField(hash_dict["new_name"], FULL_MASK, 20, 0, BCSVType.STRING_OFFSET),
            BCSVField(hash_dict["type"], FULL_MASK, 8, 0, BCSVType.LONG),
            BCSVField(hash_dict["unlock"], FULL_MASK, 12, 0, BCSVType.LONG),
            BCSVField(hash_dict["radius"], FULL_MASK, 0, 0, BCSVType.FLOAT),
            BCSVField(hash_dict["angle"], FULL_MASK, 4, 0, BCSVType.FLOAT),
        ]

        mini_bcsv = BCSV(fields)

        for galaxy in galaxy_shuffle:
            entry: BCSVEntry = BCSVEntry()
            entry[hash_dict["name"]] = galaxy.old_name
            entry[hash_dict["new_name"]] = galaxy.new_name

            if galaxy.new_name in major_galaxy_list_ign:
                galaxy_type = GalaxyType.MAJOR
            elif galaxy.new_name in minor_galaxy_list_ign + specials_galaxy_list_ign:
                galaxy_type = GalaxyType.MINOR
            elif galaxy.new_name in boss_galaxy_list_ign:
                galaxy_type = GalaxyType.BOSS

            entry[hash_dict["type"]] = galaxy_type
            entry[hash_dict["unlock"]] = requirements[galaxy.dome_index][galaxy.orbit_index]
            entry[hash_dict["radius"]] = (galaxy.orbit_index + 2) * 2000.0
            entry[hash_dict["angle"]] = galaxy.orbit_index * 230.0 % 360.0
            
            logger.debug(entry)

            mini_bcsv.add_bcsv_entry(entry)

        bowser_entry = BCSVEntry()
        bowser_entry[hash_dict["name"]] = "KoopaBattleVs3Galaxy"
        bowser_entry[hash_dict["new_name"]] = "KoopaBattleVs3Galaxy"
        bowser_entry[hash_dict["type"]] = GalaxyType.BOSS
        bowser_entry[hash_dict["unlock"]] = goal_count
        bowser_entry[hash_dict["radius"]] = 0.0
        bowser_entry[hash_dict["angle"]] = 0.0

        logger.debug(bowser_entry)

        mini_bcsv.add_bcsv_entry(bowser_entry)

        return mini_bcsv

class Network(PatchObject):
    def create(self, **kwargs) -> BCSV:
        network_bcsv = BCSV()
        network_bcsv.add_bcsv_field(BCSVField(hash_dict["address"], FULL_MASK, 0, 0, BCSVType.LONG), 0)
        network_bcsv.add_bcsv_field(BCSVField(hash_dict["port"], FULL_MASK, 4, 0, BCSVType.UNSIGNED_LONG), 0)

        network_entry = BCSVEntry()
        network_entry[hash_dict["address"]] = 0x7F000001 # is 127.0.0.1 (localhost)
        network_entry[hash_dict["port"]] = 0x4150 # temporary (is 'AP')

        logger.debug(network_entry)
        
        network_bcsv.add_bcsv_entry(network_entry)

        return network_bcsv

class Lumas(PatchObject):
    def create(self, luma_destinations: list[GalaxyDestination], luma_requirements: dict[int, int], **kwargs) -> BCSV:
        luma_bcsv = BCSV()
        luma_bcsv.add_bcsv_field(BCSVField(hash_dict["name"], FULL_MASK, 12, 0, BCSVType.STRING_OFFSET), 0)
        luma_bcsv.add_bcsv_field(BCSVField(hash_dict["new_name"], FULL_MASK, 16, 0, BCSVType.STRING_OFFSET), 0)
        luma_bcsv.add_bcsv_field(BCSVField(hash_dict["pink_index"], FULL_MASK, 0, 0, BCSVType.LONG), -1)
        luma_bcsv.add_bcsv_field(BCSVField(hash_dict["green_index"], FULL_MASK, 4, 0, BCSVType.LONG), -1)
        luma_bcsv.add_bcsv_field(BCSVField(hash_dict["requirement"], FULL_MASK, 8, 0, BCSVType.LONG), -1)

        for galaxy in luma_destinations:
            entry: BCSVEntry = BCSVEntry()
            entry[hash_dict["name"]] = galaxy.old_name
            entry[hash_dict["new_name"]] = galaxy.new_name

            if galaxy.dome_index != -1:
                entry[hash_dict["pink_index"]] = galaxy.dome_index
                entry[hash_dict["requirement"]] = luma_requirements[galaxy.dome_index]
            else:
                entry[hash_dict["pink_index"]] = -1
                entry[hash_dict["requirement"]] = -1
            
            if galaxy.orbit_index != -1:
                entry[hash_dict["green_index"]] = galaxy.orbit_index
            else:
                entry[hash_dict["green_index"]] = -1

            logger.debug(entry)

            luma_bcsv.add_bcsv_entry(entry)
        
        castle_entry: BCSVEntry = BCSVEntry()
        castle_entry[hash_dict["name"]] = "PeachCastleFinalGalaxy"
        castle_entry[hash_dict["new_name"]] = "PeachCastleFinalGalaxy"
        castle_entry[hash_dict["pink_index"]] = -1
        castle_entry[hash_dict["green_index"]] = 3
        castle_entry[hash_dict["requirement"]] = -1

        logger.debug(castle_entry)

        luma_bcsv.add_bcsv_entry(castle_entry)

        return luma_bcsv
            
class Gateway(PatchObject):
    def create(self, gateway_galaxy: GalaxyDestination, **kwargs) -> BCSV:
        gateway_bcsv = BCSV()
        gateway_bcsv.add_bcsv_field(BCSVField(hash_dict["name"], FULL_MASK, 0, 0, BCSVType.STRING_OFFSET), 0)
        gateway_bcsv.add_bcsv_field(BCSVField(hash_dict["new_name"], FULL_MASK, 4, 0, BCSVType.STRING_OFFSET), 0)

        entry: BCSVEntry = BCSVEntry()
        entry[hash_dict["name"]] = gateway_galaxy.old_name
        entry[hash_dict["new_name"]] = gateway_galaxy.new_name

        logger.debug(entry)

        gateway_bcsv.add_bcsv_entry(entry)

        return gateway_bcsv

class DomeShuffle(PatchObject):
    def create(self, shuffle: dict[int, int], **kwargs) -> BCSV:
        shuffle_bcsv = BCSV()
        shuffle_bcsv.add_bcsv_field(BCSVField(hash_dict["old_index"], FULL_MASK, 0, 0, BCSVType.LONG), -1)
        shuffle_bcsv.add_bcsv_field(BCSVField(hash_dict["new_index"], FULL_MASK, 4, 0, BCSVType.LONG), -1)

        for old_index, new_index in shuffle.items():
            entry: BCSVEntry = BCSVEntry()
            entry[hash_dict["old_index"]] = old_index
            entry[hash_dict["new_index"]] = new_index

            logger.debug(entry)

            shuffle_bcsv.add_bcsv_entry(entry)

        return shuffle_bcsv    

class MarioColours(PatchObject):
    def create(self, colours: dict[str, str], **kwargs) -> BCSV:
        colours_bcsv = BCSV()
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["body_part"], FULL_MASK, 0, 0, BCSVType.STRING_OFFSET), 0)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["colour"], FULL_MASK, 4, 0, BCSVType.STRING_OFFSET), 0)

        for body_part, colour in colours.items():
            entry = BCSVEntry()
            entry[hash_dict["body_part"]] = body_part
            entry[hash_dict["colour"]] = colour

            logger.debug(entry)

            colours_bcsv.add_bcsv_entry(entry)

        return colours_bcsv

class StarColours(PatchObject):
    def create(self, star_colours: dict[str, list[int]], **kwargs) -> BCSV:
        colours_bcsv = BCSV()
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["stage_name"], FULL_MASK, 32, 0, BCSVType.STRING_OFFSET), 0)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_1"], FULL_MASK, 0, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_2"], FULL_MASK, 4, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_3"], FULL_MASK, 8, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_4"], FULL_MASK, 12, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_5"], FULL_MASK, 16, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_6"], FULL_MASK, 20, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_7"], FULL_MASK, 24, 0, BCSVType.LONG), -1)
        colours_bcsv.add_bcsv_field(BCSVField(hash_dict["scenario_8"], FULL_MASK, 28, 0, BCSVType.LONG), -1)

        for stage, indices in star_colours.items():
            entry = BCSVEntry()
            entry[hash_dict["stage_name"]] = stage
            entry[hash_dict["scenario_1"]] = indices[0]
            entry[hash_dict["scenario_2"]] = indices[1]
            entry[hash_dict["scenario_3"]] = indices[2]
            entry[hash_dict["scenario_4"]] = indices[3]
            entry[hash_dict["scenario_5"]] = indices[4]
            entry[hash_dict["scenario_6"]] = indices[5]
            entry[hash_dict["scenario_7"]] = indices[6]
            entry[hash_dict["scenario_8"]] = indices[7]

            logger.debug(entry)

            colours_bcsv.add_bcsv_entry(entry)

        return colours_bcsv

class Options(PatchObject):
    def create(self, hide_galaxy: int, star_colors: int, **kwargs) -> BCSV:
        options_bcsv = BCSV()
        options_bcsv.add_bcsv_field(BCSVField(hash_dict["name"], FULL_MASK, 4, 0, BCSVType.STRING_OFFSET), 0)
        options_bcsv.add_bcsv_field(BCSVField(hash_dict["value"], FULL_MASK, 0, 0, BCSVType.LONG), -1)

        galaxy_entry = BCSVEntry()
        galaxy_entry[hash_dict["name"]] = "hide_galaxy"
        galaxy_entry[hash_dict["value"]] = hide_galaxy

        colour_entry = BCSVEntry()
        colour_entry[hash_dict["name"]] = "star_colours"
        colour_entry[hash_dict["value"]] = star_colors

        logger.debug(galaxy_entry)
        logger.debug(colour_entry)

        options_bcsv.add_bcsv_entry(galaxy_entry)
        options_bcsv.add_bcsv_entry(colour_entry)

        return options_bcsv

class PatchFile:
    objects: list[PatchObject]

    def __init__(self):
        self.objects = [
            Domes(),
            Network(),
            Lumas(),
            Gateway(),
            DomeShuffle(),
            MarioColours(),
            StarColours(),
            Options(),
        ]

    @staticmethod
    def _parse_galaxies(galaxies: dict[str, str]) -> tuple[list[GalaxyDestination], list[GalaxyDestination], GalaxyDestination]:
        dome_destinations = []
        luma_destinations = []
        gateway_destination = None

        for location, new_galaxy_name in galaxies.items():
            old_galaxy_name = DEFAULT_LOCATIONS[location]
            old_galaxy_ign = region_list[old_galaxy_name].in_game_name
            new_galaxy_ign = region_list[new_galaxy_name].in_game_name

            if DestinationType.DOME in location:
                segments = location.split(" ")
                dome_index = int(segments[1])
                orbit_index = ORBIT_CONVERTER[segments[2]]

                destination = GalaxyDestination(old_galaxy_ign, new_galaxy_ign, DestinationType.DOME, dome_index, orbit_index)
                dome_destinations.append(destination)

            elif DestinationType.HUNGRY_LUMA in location:
                dome_index, orbit_index = LUMA_CONVERTER[old_galaxy_name]
                destination = GalaxyDestination(old_galaxy_ign, new_galaxy_ign, DestinationType.HUNGRY_LUMA, dome_index, orbit_index)
                luma_destinations.append(destination)

            elif DestinationType.LAUNCH_STAR in location:
                dome_index, orbit_index = LUMA_CONVERTER[old_galaxy_name]
                destination = GalaxyDestination(old_galaxy_ign, new_galaxy_ign, DestinationType.LAUNCH_STAR, dome_index, orbit_index)
                luma_destinations.append(destination)
                
            elif DestinationType.GATEWAY in location:
                if gateway_destination:
                    raise ValueError(f"Already parsed a gateway location: {gateway_destination}")
                destination = GalaxyDestination(old_galaxy_ign, new_galaxy_ign, DestinationType.GATEWAY, -1, -1)
                gateway_destination = destination

            else:
                raise ValueError(f"Cannot parse location name: {location}")
        return dome_destinations, luma_destinations, gateway_destination

    @staticmethod
    def _parse_galaxy_counts(galaxy_counts: dict[str, int]) -> dict[int, dict[int, int]]:
        requirements = {i: {} for i in range(1, 7)}
        for location, requirement in galaxy_counts.items():
            dome_index = int(location[1])
            orbit_index = int(location[3:])

            requirements[dome_index][orbit_index] = requirement
        return requirements

    @staticmethod
    def _parse_luma_feed_counts(luma_galaxy_counts: dict[str, int]) -> dict[int, int]:
        requirements = {}
        for location, requirement in luma_galaxy_counts.items():
            if DestinationType.DOME in location:
                segments = location.split(" ")
                index = int(segments[1]) - 1
            elif DestinationType.GATEWAY in location:
                index = 6
                
            requirements[index] = requirement
        
        return requirements

    @staticmethod
    def _parse_dome_shuffle(dome_shuffle: dict[str, str]) -> dict[int, int]:
        shuffle = {}
        for old_dome, new_dome in dome_shuffle.items():
            old_index = int(old_dome[-1])
            new_index = int(new_dome[-1])

            shuffle[old_index] = new_index
        return shuffle

    @staticmethod
    def _parse_locations(locations: dict) -> dict[str, list[int]]:
        location_information: dict[str, list[int]] = {galaxy: [-1] * 8 for galaxy in galaxies_list_ign}
        for location, info in locations.items():
            location_data = all_location_table[location]

            classification = ItemClassification.__getitem__(info["classification"])
            match classification & 0b111:
                case ItemClassification.progression:
                    frame = 5
                case ItemClassification.useful:
                    frame = 6
                case ItemClassification.trap:
                    frame = 7
                case _:
                    frame = 4
            location_information[location_data.in_game_galaxy_name][location_data.game_address] = frame
        return location_information

    @classmethod
    def parse(cls, patch_file: str) -> bytes:
        obj = cls()

        with zipfile.ZipFile(patch_file, "r") as zf:
            output = json.loads(zf.read("patch.json").decode('shift-jis'))

        _check_server_version(output)

        logger.debug("Parsing galaxies...")
        dome_destinations, luma_destinations, gateway_destination = PatchFile._parse_galaxies(output["Galaxies"])

        logger.debug("Parsing galaxy counts...")
        requirements = PatchFile._parse_galaxy_counts(output["Galaxy Counts"])

        logger.debug("Parsing hungry luma feed counts....")
        luma_requirements = PatchFile._parse_luma_feed_counts(output["Options"]["observatory_luma_counts"])

        logger.debug("Parsing dome shuffle...")
        shuffle = PatchFile._parse_dome_shuffle(output["Options"]["dome_shuffle"])

        logger.debug("Parsing locations...")
        colour_frames = PatchFile._parse_locations(output["Locations"])

        logger.info("Creating empty resource archive...")

        PatchObject.arc_file = Rarc.create_empty()
        PatchObject.arc_file.get_node('').name = "Patch"
        
        for object in obj.objects:
            logger.info(f"Creating {object.__class__.__name__}.bcsv inside the archive...")
            
            object.update(galaxy_shuffle=dome_destinations,
                          luma_destinations=luma_destinations,
                          gateway_galaxy=gateway_destination,
                          requirements=requirements,
                          luma_requirements=luma_requirements,
                          shuffle=shuffle,
                          colours=output["Options"]["mario_colors"],
                          star_colours=colour_frames,
                          goal_count=output["Options"]["stars_to_finish"],
                          hide_galaxy=output["Options"]["hide_galaxy"],
                          star_colors=output["Options"]["star_colors"])

        return PatchObject.arc_file.get_bytes()

def _check_server_version(ap_output: dict):
    """Compares the version provided in the patch manifest against the client's version."""
    ap_world_version: str = ap_output[AP_WORLD_VERSION_NAME]
    if ap_world_version != CLIENT_VERSION:
        raise Utils.VersionException(f"Error! Server was generated with a different {GAME_NAME} " +
             f"APWorld version.\nThe client version is {CLIENT_VERSION}!\nPlease verify you are using the " +
             f"same APWorld as the generator, which is '{ap_world_version}'")
