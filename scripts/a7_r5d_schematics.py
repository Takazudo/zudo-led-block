#!/usr/bin/env python3
"""Reproduce the R5D KiCad schematic projects in empty staging, or check the committed files."""
import argparse
import json
import re
import uuid
from pathlib import Path

from a7_electronics import symbol_definition

ELECTRONICS = Path(__file__).resolve().parents[1] / "engineering/a7/electronics"
CANDIDATE = ELECTRONICS / "r5d"
LEAF_ROOT = "26d883b7-a02f-5eae-8fd6-186ad5fb107d"
HEADER = "PH-1X10RG(2)"
PIN_NAMES = {"Power5": ["-12V", "GND", "GND", "GND", "+12V"], "SolderLand": ["LAND"]}


def left_uuid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "r5d/left/" + key))


def q(value):
    return json.dumps(value, ensure_ascii=False)


def symbol_source(name):
    pins = [(str(i), pin, "passive") for i, pin in enumerate(PIN_NAMES[name], 1)]
    definition, positions, _ = symbol_definition(name, pins)
    reference = "J" if name == "Power5" else "TP"
    definition = definition.replace(f'(property "Reference" "{name[0]}"', f'(property "Reference" "{reference}"')
    return definition.replace('"LightBlock:', '"R5D:', 1), positions


def new_left_instance(ref, typ, value, footprint, nets, x, y):
    _, pins = symbol_source(typ)
    fitted = typ == "Power5"
    lines = [f'(symbol (lib_id "R5D:{typ}") (at {x} {y} 0) (unit 1) '
             f'(in_bom {"yes" if fitted else "no"}) (on_board yes) (dnp no) (uuid "{left_uuid(ref)}")']
    for key, val, offset in [("Reference", ref, -10), ("Value", value, -7),
                             ("Footprint", "R5D:" + footprint, 0),
                             ("MPN", HEADER if fitted else "", 0)]:
        hide = " (hide yes)" if not offset else ""
        lines.append(f'(property "{key}" {q(val)} (at {x} {y + offset:.2f} 0) '
                     f'(effects (font (size 1.15 1.15)){hide}))')
    for pin, *_ in pins:
        lines.append(f'(pin "{pin}" (uuid "{left_uuid(ref + "/pin/" + pin)}"))')
    lines.append(f'(instances (project "left" (path "/{LEAF_ROOT}" (reference "{ref}") (unit 1)))))')
    for net, (pin, _, _, px, py, angle) in zip(nets, pins, strict=True):
        ax, ay = x + px, y - py
        ex = ax + (-6.35 if angle == 0 else 6.35)
        label_angle = 180 if angle == 0 else 0
        wire_id = left_uuid(f"{ref}/{pin}/wire")
        label_id = left_uuid(f"{ref}/{pin}/label")
        lines += [
            f'(wire (pts (xy {ax:.2f} {ay:.2f}) (xy {ex:.2f} {ay:.2f})) '
            f'(stroke (width 0) (type default)) (uuid "{wire_id}"))',
            f'(global_label "{net}" (shape passive) (at {ex:.2f} {ay:.2f} {label_angle}) '
            f'(effects (font (size 1.15 1.15)) (justify {"right" if label_angle else "left"})) (uuid "{label_id}"))'
        ]
    return "\n".join(lines)


def leaf_schematic(text, side):
    text = text.replace('(project "led_leaf"', f'(project "{side}"')
    text = text.replace('Two identical LED leaves.', 'R5D separate left/right assemblies.')
    # The authoritative optical PCB names its nets without a root-sheet '/'.
    # Explicit globals give the standalone candidate projects exactly those names.
    pattern = (r'\(label "([^"]+)" \(at ([\d.]+) ([\d.]+) 0\) '
               r'\(effects \(font \(size 1.15 1.15\)\) \(justify (left|right) bottom\)\)')
    def global_label(m):
        net, x, y, side = m.groups()
        angle = 180 if side == "right" else 0
        return (f'(global_label "{net}" (shape passive) (at {x} {y} {angle}) '
                f'(effects (font (size 1.15 1.15)) (justify {side}))')
    text = re.sub(pattern, global_label, text)
    if '(label "' in text:
        raise ValueError("Unconverted leaf label")
    if side == "right":
        return text
    definitions = "\n".join(symbol_source(name)[0] for name in PIN_NAMES)
    text = text.replace('(lib_symbols\n', '(lib_symbols\n' + definitions + '\n', 1)
    rows = [
        new_left_instance("J3", "Power5", HEADER + " 5P", "PH_1x05_RA",
                          ["-12V_RAW", "GND", "GND", "GND", "+12V_RAW"], 304.80, 63.50)
    ]
    for i, (land, net) in enumerate([("L+", "+12V_RAW"), ("L0", "GND"), ("L−", "-12V_RAW")], 1):
        rows.append(new_left_instance(f"TP{i}", "SolderLand", land, "SolderLand",
                                      [net], 304.80, 81.28 + i * 22.86))
    note = ("RACK INPUT J3: pin 1 at RED STRIPE -12V. Either full IDC row.\n"
            "RAW rails to controller J5 only. TP1 -> J5.1; TP2 -> J5.2; TP3 -> J5.3.\n"
            "J1/J2 VLED remains the switched and limited LED rail.")
    rows.append(f'(text {q(note)} (at 266.7 185.42 0) (effects (font (size 1.27 1.27)) '
                f'(justify left)) (uuid "{left_uuid("notes")}"))')
    return text.rstrip()[:-1] + "\n".join(rows) + "\n)\n"


def files():
    out = {}
    definitions = [symbol_source(name)[0].replace('"R5D:', '"', 1) for name in PIN_NAMES]
    out["R5D.kicad_sym"] = ('(kicad_symbol_lib (version 20241209) (generator "r5d")\n'
                            + "\n".join(definitions) + "\n)\n")
    for board in ("left", "right", "controller"):
        original = "controller" if board == "controller" else "led_leaf"
        source = ELECTRONICS / original
        text = (source / (original + ".kicad_sch")).read_text()
        text = re.sub(r'^\(title_block .*$', f'(title_block (title "Zudo LED Block R5D {board}") '
                      '(rev "A7-3HP-R5D") (company "Zudo") '
                      '(comment 1 "Digital design candidate. Physical qualification pending."))',
                      text, count=1, flags=re.M)
        if board == "controller":
            for old, new in [('POWER + / G / -', HEADER + ' 3P'), ('LightBlock:PICO3', 'R5D:PH_1x03_RA'),
                             ('530470310', HEADER), ('C122442', '')]:
                if text.count('"' + old + '"') != 1:
                    raise ValueError(f"Unexpected J5 identity: {old}")
                text = text.replace('"' + old + '"', '"' + new + '"')
            # Retain the exact vendor drawing on both sides of the J5 schematic/PCB link.
            field = re.search(r'\(property "MPN" "PH-1X10RG\(2\)"[^\n]+', text)
            drawing = "https://akizukidenshi.com/goodsaffix/PH-1X__RG(2)_2021.pdf"
            if not field:
                raise ValueError("Missing J5 MPN")
            text = text[:field.end()] + "\n" + field[0].replace(
                '"MPN" "PH-1X10RG(2)"', f'"Datasheet" "{drawing}"') + text[field.end():]
            out[f"{board}/controller.kicad_dru"] = (source / "controller.kicad_dru").read_text()
        else:
            text = leaf_schematic(text, board)
        out[f"{board}/{board}.kicad_sch"] = text
        out[f"{board}/{board}.kicad_pro"] = (source / (original + ".kicad_pro")).read_text().replace(original, board)
        sym = (f'(sym_lib_table (version 7)\n  (lib (name "LightBlock") (type "KiCad") '
               f'(uri "${{KIPRJMOD}}/../../{original}/LightBlock.kicad_sym") (options "") (descr "Inherited symbols"))')
        if board == "left":
            sym += '\n  (lib (name "R5D") (type "KiCad") (uri "${KIPRJMOD}/../R5D.kicad_sym") (options "") (descr "R5D connector and lands"))'
        out[f"{board}/sym-lib-table"] = sym + '\n)\n'
        fp = (source / "fp-lib-table").read_text().strip()[:-1]
        fp = fp.replace('${KIPRJMOD}/', '${KIPRJMOD}/../')
        if board != "right":
            fp += '\n  (lib (name "R5D") (type "KiCad") (uri "${KIPRJMOD}/../R5D.pretty") (options "") (descr "R5D right-angle cut headers and wire lands"))'
        out[f"{board}/fp-lib-table"] = fp + '\n)\n'
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stage", type=Path, help="existing empty staging directory")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.stage and (not args.stage.is_dir() or any(args.stage.iterdir())):
        parser.error("staging directory must exist and be empty")
    for name, data in files().items():
        if args.check:
            if (CANDIDATE / name).read_text() != data:
                raise SystemExit(f"R5D schematic project drift: {name}")
        else:
            path = args.stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
    print("PASS R5D schematic projects")


if __name__ == "__main__":
    main()
