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

    def test_both_rows_require_both_longitudinal_stops(self):
        for mode in ("outer", "inner"):
            parts,_ = model(json.loads(CONTRACT.read_text()), mode)
            for missing in [p for p in parts if p[0]=="IDC端ストッパー"]:
                with self.assertRaisesRegex(ValueError, "1ピッチ"):
                    check_key_and_contacts([p for p in parts if p is not missing], mode)

    def test_closed_fork_blocks_removable_key(self):
        parts,_ = model(json.loads(CONTRACT.read_text()), "inner")
        # A permanent crosspiece in front of the cheek would trap the board.
        bridge = ("固定橋", "guide", (4.9,76,29.05),(5.25,78,30.35))
        with self.assertRaisesRegex(ValueError, "キー着脱経路"):
            check_key_and_contacts(parts+[bridge], "inner")

    def test_socket_insertion_region_reaches_pin(self):
        parts,_ = model(json.loads(CONTRACT.read_text()), "inner")
        moved = [(n,k,(a[0],a[1],a[2]+6.9),(b[0],b[1],b[2]+6.9))
                 if n.startswith("IDC 接点") else (n,k,a,b) for n,k,a,b in parts]
        with self.assertRaisesRegex(ValueError, "IDCピン挿入域"):
            check_key_and_contacts(moved, "inner")

    def test_reference_depths_from_panel_back(self):
        for mode in ("outer","inner"):
            parts,_ = model(json.loads(CONTRACT.read_text()),mode)
            def depth(prefix):
                return max(p[3][2] for p in parts if p[0].startswith(prefix))
            for name,mm in [("5P ",40.54),("IDC 10P",41.44),
                            ("IDC端ストッパー",41.44),("リボン直出し",51.46)]:
                self.assertAlmostEqual(depth(name),mm)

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
