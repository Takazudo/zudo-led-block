import json
import unittest

from scripts.a7_leaf_power import CONTRACT, cable_map, check_key_and_contacts, geometry_check, model, validate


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

    def test_reverse_and_offsets(self):
        contract = json.loads(CONTRACT.read_text())
        self.assertEqual(cable_map(contract,reverse=True),["+12V","GND","GND","GND","-12V"])
        self.assertEqual(cable_map(contract,shift=1),["GND","GND","GND","+12V",None])
        self.assertEqual(cable_map(contract,shift=-1),[None,"-12V","GND","GND","GND"])

    def test_misaligned_idc_row_is_rejected(self):
        for mode in ("outer","inner"):
            parts,_ = model(json.loads(CONTRACT.read_text()),mode)
            for i,(name,kind,lo,hi) in enumerate(parts):
                if name.startswith("IDC 接点"):
                    parts[i] = (name,kind,(lo[0]+.2,*lo[1:]),(hi[0]+.2,*hi[1:]))
            with self.assertRaisesRegex(ValueError,"IDC嵌合列"):
                check_key_and_contacts(parts,mode)

    def test_housing_intersection_is_rejected(self):
        parts, _ = model(json.loads(CONTRACT.read_text()), "inner")
        index = next(i for i, part in enumerate(parts) if part[0].endswith("メス外装"))
        name, material, lo, hi = parts[index]
        offset = (0, 25, 12)
        parts[index] = (name, material, tuple(x+d for x,d in zip(lo,offset)),
                        tuple(x+d for x,d in zip(hi,offset)))
        with self.assertRaisesRegex(ValueError, "left_diffuser"):
            geometry_check(parts)
