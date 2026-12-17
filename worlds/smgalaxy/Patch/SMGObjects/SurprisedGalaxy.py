import copy
from io import BytesIO
import logging

from gclib.j3d import BDL
from wiithon.formats.rarc import Rarc
from wiithon.formats.yaz0 import Yaz0

from ..extensions import SMGObject
from ...Constants.constants import PATCH_LOGGER
from ...Constants.patch_constants import OBJECT_DATA_PATH, SURPRISED_GALAXY_PATH, GATEWAY_IN_GAME, SURPRISED_BDL_BASE_NAME, SURPRISED_BTK_BASE_NAME
from ...regions import specials_galaxy_list_ign


logger: logging.Logger = logging.getLogger(PATCH_LOGGER)

class SurprisedGalaxy(SMGObject):
    arc_file: Rarc
    bdl: BDL

    def __init__(self):
        super().__init__(SURPRISED_GALAXY_PATH)

        compressed_bytes = self.patcher.read_file(self.path)
        uncompressed_bytes = Yaz0.read(BytesIO(compressed_bytes)).data
        self.arc_file = Rarc.read(BytesIO(uncompressed_bytes))

        bdl_entry = self.arc_file.get_file(SURPRISED_BDL_BASE_NAME)
        self.bdl = BDL(BytesIO(bdl_entry.data))

        for joint in self.bdl.jnt1.joints:
            scale = 3.14
            joint.bounding_sphere_radius *= scale
            joint.scale.x *= scale
            joint.scale.y *= scale
            joint.scale.z *= scale
            joint.bounding_box_min.x *= scale
            joint.bounding_box_min.y *= scale
            joint.bounding_box_min.z *= scale
            joint.bounding_box_max.x *= scale
            joint.bounding_box_max.y *= scale
            joint.bounding_box_max.z *= scale

        self.bdl.jnt1.save()
        for chunk in self.bdl.chunks:
            chunk.save()
        self.bdl.save()
    
    def update(self) -> None:
        for galaxy_name in specials_galaxy_list_ign:
            if galaxy_name == GATEWAY_IN_GAME:
                # Case handled by SMGObject Gateway
                continue

            new_arc_file = copy.deepcopy(self.arc_file)

            new_name = "mini" + galaxy_name.lower()
            new_arc_file.get_node('').name = new_name
            new_arc_file.get_file(SURPRISED_BTK_BASE_NAME).name = new_name + '.btk'
            new_bdl_entry = new_arc_file.get_file(SURPRISED_BDL_BASE_NAME)
            new_bdl_entry.name = new_name + '.bdl'
            new_arc_file.replace_file(new_bdl_entry.name, self.bdl.data.getvalue())

            new_file_path = OBJECT_DATA_PATH + "Mini" + galaxy_name + '.arc'
            
            logger.debug(f"Creating {new_file_path}.arc")

            self.patcher.add_file(new_file_path, new_arc_file.get_bytes())
