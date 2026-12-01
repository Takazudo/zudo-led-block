import json
import unittest

from scripts.a7_leaf_power import CONTRACT, geometry_check, model, validate


class LeafPowerTest(unittest.TestCase):
    def test_swapped_jumper_is_rejected(self):
        contract = json.loads(CONTRACT.read_text())
        contract["wires"][0]["j5"] = 3
        with self.assertRaisesRegex(ValueError, "ランド導通"):
            validate(contract)

    def test_swapped_lands_are_rejected(self):
        contract = json.loads(CONTRACT.read_text())
        a,b = contract["wires"][0],contract["wires"][2]
        a["land"],b["land"] = b["land"],a["land"]
        with self.assertRaisesRegex(ValueError, "ランド導通"):
            validate(contract)

    def test_housing_intersection_is_rejected(self):
        parts, _ = model(json.loads(CONTRACT.read_text()), "inner")
        index = next(i for i, part in enumerate(parts) if part[0].endswith("メス外装"))
        name, material, lo, hi = parts[index]
        offset = (0, 25, 12)
        parts[index] = (name, material, tuple(x+d for x,d in zip(lo,offset)),
                        tuple(x+d for x,d in zip(hi,offset)))
        with self.assertRaisesRegex(ValueError, "left_diffuser"):
            geometry_check(parts)
