import json
import unittest

from scripts.a7_leaf_power import CONTRACT, geometry_check, model, validate


class LeafPowerTest(unittest.TestCase):
    def test_swapped_jumper_is_rejected(self):
        contract = json.loads(CONTRACT.read_text())
        contract["wires"][0]["j5"] = 3
        with self.assertRaisesRegex(ValueError, "ランド導通"):
            validate(contract)

    def test_housing_intersection_is_rejected(self):
        parts, _ = model(json.loads(CONTRACT.read_text()), "inner")
        parts.append(("J5 メス外装", "housing", (1, 40, 20), (3, 54, 22)))
        with self.assertRaisesRegex(ValueError, "left_diffuser"):
            geometry_check(parts)
