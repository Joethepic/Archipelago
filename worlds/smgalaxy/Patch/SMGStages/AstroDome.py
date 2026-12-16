from wiithon.formats.bcsv import BCSV

from ..extensions import SMGObject
from ..hashtable import hash_to_name
from ...Constants.patch_constants import ASTRO_DOME_PATH


INDEX_TO_LAYER = {
    0: "layera",
    1: "layerb",
    2: "layerc",
    3: "layerd",
    4: "layere",
    5: "layerf",
}

class AstroDomes(SMGObject):
    def __init__(self):
        super().__init__(ASTRO_DOME_PATH)

    def update(self) -> None:
        for i in range(6):
            layer = INDEX_TO_LAYER[i]

            with self.patcher.edit_as(f"{self.path}/jmp/placement/{layer}/objinfo", BCSV, field_names=hash_to_name, str_fmt="shift-jis") as bcsv:
                for entry in bcsv.entries:
                    if entry["name"] != "AstroDome":
                        continue
                    entry["pos_y"] = -625.0

            with self.patcher.edit_as(f"{self.path}/jmp/start/{layer}/startinfo", BCSV, field_names=hash_to_name, str_fmt="shift-jis") as bcsv:
                for entry in bcsv.entries:
                    if entry["name"] != "Mario":
                        continue
                    entry["pos_y"] = -625.0
