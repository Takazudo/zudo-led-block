"""Build isolated editable R5D leaf boards from the pinned, routed 0.8 mm A7 leaf.

Top-view KiCad X-right/Y-down: Z = 28.4 - u for both leaves. Front copper
faces -X on the left (Y=22.5+v), +X on the right (Y=105-v).
No KiCad zone operation or manufacturing file generation is involved.
"""
import argparse
import hashlib
import json
from a7_jlc_package import parse_sexp, kid, kids, nums
from a7_optical_pcb import complement_rectangles, trace_corridors, spec
import re
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "engineering/a7/electronics"
SOURCE = BASE / "led_leaf/led_leaf.kicad_pcb"
DEST = BASE / "r5d"
SHEET = "26d883b7-a02f-5eae-8fd6-186ad5fb107d"
POSITIVE, GROUND, NEGATIVE = "+12V_RAW", "GND", "-12V_RAW"
INPUT_NETS = [NEGATIVE, GROUND, GROUND, GROUND, POSITIVE]


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "r5d/left/" + name))


def fmt(number):
    return f"{number:.6f}".rstrip("0").rstrip(".") or "0"


def point(pair):
    return " ".join(fmt(n) for n in pair)


def geometry_line(kind, layer, a, b, width):
    return (f'({kind} (start {point(a)}) (end {point(b)}) '
            f'(stroke (width {width}) (type default)) (layer "{layer}") '
            f'(uuid "{uid(f"{kind}/{layer}/{a}/{b}")}"))')


def text(label, xy, size, angle=0):
    return (f'(gr_text "{label}" (at {point(xy)} {angle}) (layer "F.SilkS") '
            f'(uuid "{uid(label)}") (effects (font (size {size} {size}) (thickness 0.15))))')


def tracks(net, layer, points, width=.5):
    return [f'(segment (start {point(a)}) (end {point(b)}) (width {width}) '
            f'(layer "{layer}") (net "{net}") (uuid "{uid(f"{layer}/{net}/{a}/{b}")}"))'
            for a,b in zip(points, points[1:])]


def footprint(name, ref=None, xy=None, nets=()):
    header = name == "PH_1x05_RA"
    instance = ref is not None
    key = ref or name
    title = f"R5D:{name}" if instance else name
    parts = [f'(footprint "{title}"']
    if not instance:
        parts.append('(version 20260206) (generator "r5d_leaf_boards")')
    parts.append('(layer "F.Cu")')
    if instance:
        parts.append(f'(uuid "{uid(ref)}") (at {point(xy)}) (path "/{SHEET}/{uid(ref)}")')
    land_values = {"TP1":"L+","TP2":"L0","TP3":"L−"}
    value = "PH-1X10RG(2) 5P" if header else land_values.get(ref,"SolderLand")
    for field, content in (("Reference",ref or "REF**"),("Value",value)):
        parts.append(f'(property "{field}" "{content}" (at 0 0) (layer "F.Fab") '
                     f'(hide yes) (uuid "{uid(key+field)}") (effects (font (size 1 1))))')
    parts.append('(attr through_hole)' if header else '(attr smd exclude_from_pos_files exclude_from_bom)')
    if header:
        # Body starts 1.5 mm from the hole axis; F.Fab also depicts the 6 mm posts.
        for label,layer,start,end,width in [
                ("body","F.Fab",(-4.04,-1.27),(-1.5,11.43),.1),
                ("courtyard","F.CrtYd",(-10.29,-1.52),(1.15,11.68),.05)]:
            parts.append(f'(fp_rect (start {point(start)}) (end {point(end)}) '
                         f'(stroke (width {width}) (type default)) (fill no) '
                         f'(layer "{layer}") (uuid "{uid(key+label)}"))')
        for i in range(5):
            y = i*2.54
            parts.append(f'(fp_rect (start -10.04 {fmt(y-.32)}) (end -4.04 {fmt(y+.32)}) '
                         f'(stroke (width 0.08) (type default)) (fill no) '
                         f'(layer "F.Fab") (uuid "{uid(key+"post"+str(i))}"))')
    for i in range(5 if header else 1):
        if header:
            shape = 'thru_hole ' + ('rect' if i==0 else 'circle')
            geometry = f'(at 0 {fmt(i*2.54)}) (size 1.8 1.8) (drill 1.02) (layers "*.Cu" "*.Mask")'
        else:
            shape = 'smd roundrect'
            geometry = '(at 0 0) (size 2.2 1.3) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12)'
        binding = ""
        if instance:
            function = ["-12V","GND","GND","GND","+12V"][i] if header else "LAND"
            binding = f' (net "{nets[i]}") (pinfunction "{function}") (pintype "passive")'
        parts.append(f'(pad "{i+1}" {shape} {geometry}{binding} (uuid "{uid(key+"pad"+str(i+1))}"))')
    return "\n\t".join(parts) + "\n)"


def key_bore(instance=False):
    name = "R5D:GuideKey_NPTH_1.4" if instance else "GuideKey_NPTH_1.4"
    header = (f'(layer "F.Cu") (uuid "{uid("H1")}") (at -1.275 54)'
              if instance else '(version 20260206) (generator "r5d_leaf_boards") (layer "F.Cu")')
    ref = "H1" if instance else "REF**"
    return (f'(footprint "{name}" {header}\n'
            f'  (property "Reference" "{ref}" (at 0 0) (layer "F.Fab") (hide yes) '
            f'(uuid "{uid(name+"/Reference")}") (effects (font (size 1 1))))\n'
            f'  (property "Value" "GuideKey_NPTH_1.4" (at 0 0) (layer "F.Fab") (hide yes) '
            f'(uuid "{uid(name+"/Value")}") (effects (font (size 1 1))))\n'
            '  (attr board_only exclude_from_pos_files exclude_from_bom)\n'
            '  (pad "" np_thru_hole circle (at 0 0) (size 1.4 1.4) (drill 1.4) '
            f'(layers "*.Cu" "*.Mask") (uuid "{uid(name+"/hole")}")))')



def reposition_base(source):
    # Physical LED and SH4 centers lie on u=4.5 and retain their exact
    # library footprints. Move the capacitors, without mirroring their pads.
    for y in (5.95,30.95,55.95,80.95):
        for old,new in ((f"(at 3.5 {y})",f"(at 5.5 {y})"),
                        (f"(start 4.3 {y})",f"(start 6.3 {y})"),
                        (f"(end 2.7 {y})",f"(end 4.7 {y})")):
            if source.count(old) != 1:
                raise ValueError(f"Ambiguous original capacitor placement/track: {old}")
            source = source.replace(old,new)
    # The notch at each retaining clip is now on the ground-bus side.
    # Keep the SH4 connector and its pin order unmodified, and bring the
    # continuous ground return around both notches on the front layer.
    trunk = r'\t\(segment\n\t\t\(start 8.45 3.2\)\n\t\t\(end 8.45 80.95\).*?\n\t\)'
    source,n = re.subn(trunk,"",source,flags=re.S)
    if n != 1:
        raise ValueError("Expected one original ground trunk")
    points = [(8.45,3.2),(8.45,21.5),(7.35,22.6),(7.35,25.8),(8.45,26.9),
              (8.45,55.95),(7.35,57.05),(7.35,59.6),(8.45,60.7),(8.45,80.95)]
    def reframe_edge(m):
        return re.sub(r'\((start|end) ([-.\d]+) ([-.\d]+)\)',
                      lambda xy:f"({xy[1]} {fmt(9-float(xy[2]))} {xy[3]})",m.group())
    source = re.sub(r'\t\(gr_line\n.*?\n\t\)',reframe_edge,source,flags=re.S)
    return append(source,tracks(GROUND,"F.Cu",points))


def update_optical_mask(source):
    """Recompute the clear openings over the optical area for the actual copper."""
    source = re.sub(r'\t\(gr_rect\n.*?\n\t\)',lambda m:"" if re.search(r'\(layer "[FB]\.Mask"\)',m.group()) else m.group(),source,flags=re.S)
    board = parse_sexp(source)
    original = json.loads((SOURCE.parent/"optical-mask.json").read_text())["sides"]
    settings = spec()["mask"]
    def nm(mm): return round(mm*1e6)
    def xy_nm(item,name): return [nm(v) for v in nums(kid(item,name))]
    additions = []
    for side in ("F","B"):
        mask,copper = side+".Mask",side+".Cu"
        protected = []
        for entry in original[mask]["protected"]:
            name = entry["id"]
            if ".trace." in name:
                continue
            a,b,c,d = entry["rect_nm"]
            if re.match(r"C[1-4]\.",name):
                a += nm(2)
                c += nm(2)
            protected.append((a,b,c,d))
        for track in kids(board,"segment"):
            if kid(track,"layer")[1] == copper:
                protected.extend(trace_corridors(xy_nm(track,"start"),xy_nm(track,"end"),
                                 xy_nm(track,"width")[0],nm(settings["trace_margin_mm"]),
                                 nm(settings["diagonal_step_mm"])))
        for via in kids(board,"via"):
            u,v = xy_nm(via,"at")
            r = xy_nm(via,"size")[0]//2 + nm(settings["via_margin_mm"])
            protected.append((u-r,v-r,u+r,v+r))
        if side == "F":
            protected.append(tuple(map(nm,(7.45,38.5,9,45.5))))  # R5D side mark
        # The new power tab has solder mask across its rear region, with
        # ordinary footprint apertures on header pins and bare solder lands.
        for a,b,c,d in complement_rectangles((0,0,nm(9),nm(82.5)),protected):
            additions.append(f'(gr_rect (start {fmt(a/1e6)} {fmt(b/1e6)}) '
                             f'(end {fmt(c/1e6)} {fmt(d/1e6)}) (stroke (width 0) (type default)) '
                             f'(fill yes) (layer "{mask}") (uuid "{uid(f"mask/{side}/{a}/{b}/{c}/{d}")}"))')
    return append(source,additions)


def via(net,xy):
    return (f'(via (at {point(xy)}) (size 0.65) (drill 0.30) (layers "F.Cu" "B.Cu") '
            f'(net "{net}") (uuid "{uid(f"via/{net}/{xy}")}"))')


def append(board, nodes):
    return board.rstrip()[:-1] + "\n" + "\n".join(nodes) + "\n)\n"


def build():
    source = SOURCE.read_text()
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != "bcf2e35d767221f5a9db0cd16769a2e503a672f522fd4f32f78012cdeb494cf9":
        raise ValueError("Review changed source PCB before generating R5D")
    # D4 is the final pixel; name its intentionally open DOUT pad the same
    # way the existing schematic netlist names its no-connect marker.
    nc_id = '(uuid "edc2f993-731a-4c36-8f5f-04b277295126")'
    if source.count(nc_id) != 1:
        raise ValueError("Expected D4.1 no-connect pad")
    source = source.replace(nc_id, '(net "unconnected-(D4-DOUT-Pad1)")\n\t\t\t'+nc_id)
    library = DEST/"R5D.pretty"
    outputs = {library/(name+".kicad_mod"): footprint(name)+"\n"
               for name in ("PH_1x05_RA","SolderLand")}
    outputs[library/"GuideKey_NPTH_1.4.kicad_mod"] = key_bore()+"\n"
    source = reposition_base(source)
    outputs[DEST/"right/right.kicad_pcb"] = update_optical_mask(append(source,[text("R5D-R",(8.25,42),1.0,90)]))
    board = source
    rear_edge = r'\t\(gr_line\n\t\t\(start 0 0\)\n\t\t\(end 0 82.5\).*?\n\t\)'
    board,count = re.subn(rear_edge,"",board,flags=re.S)
    if count != 1:
        raise ValueError("Expected one continuous A7 leaf rear edge")
    nodes = [key_bore(instance=True)]
    outline = [(0,0),(0,33.5),(-5.7,33.5),(-5.7,58.5),(0,58.5),(0,82.5)]
    for a,b in zip(outline,outline[1:]):
        nodes.append(geometry_line('gr_line','Edge.Cuts',a,b,.05))
    nodes.append(footprint("PH_1x05_RA","J3",(-2.1,37.42),INPUT_NETS))
    for i, (y,net) in enumerate([(52.15,POSITIVE),(54.45,GROUND),(56.75,NEGATIVE)],1):
        nodes.append(footprint("SolderLand",f"TP{i}",(-3.4,y),[net]))
    nodes.extend([text("R5D-L",(8.25,42),1.0,90),
                  text("−12V",(-.53,37.9),1.0,90),
                  geometry_line("gr_line","F.SilkS",(-1.4,35.3),(-5.5,35.3),.24)])
    nodes.extend(tracks(POSITIVE,"F.Cu",[(-2.1,47.58),(-3.4,48.88),(-3.4,52.15)]))
    nodes.extend(tracks(GROUND,"F.Cu",[(-2.1,39.96),(-2.1,42.5),(-2.1,45.04)]))
    nodes.extend(tracks(GROUND,"B.Cu",[(-2.1,39.96),(1.4,39.96)]))
    nodes.append(via(GROUND,(1.4,39.96)))
    nodes.extend(tracks(GROUND,"F.Cu",[(1.4,39.96),(8.45,39.96)]))
    nodes.extend(tracks(GROUND,"B.Cu",[(-2.1,45.04),(-3.8,46.74),(-3.8,54.0),(-2.3,55.5),(-1.65,55.5)]))
    nodes.append(via(GROUND,(-1.65,55.5)))
    nodes.extend(tracks(GROUND,"F.Cu",[(-1.65,55.5),(-2.35,55.5),(-3.4,54.45)]))
    nodes.extend(tracks(NEGATIVE,"B.Cu",[(-2.1,37.42),(-4.95,40.27),(-4.95,56.75)]))
    nodes.append(via(NEGATIVE,(-4.95,56.75)))
    nodes.extend(tracks(NEGATIVE,"F.Cu",[(-4.95,56.75),(-3.4,56.75)]))
    outputs[DEST/"left/left.kicad_pcb"] = update_optical_mask(append(board,nodes))
    for side in ("left", "right"):
        # KiCad schematic parity requires an explicit MPN field, including
        # the deliberately empty values on the three hand-solder lands.
        schematic = parse_sexp((DEST/side/(side+".kicad_sch")).read_text())
        fields = [{p[1]: p[2] for p in kids(symbol, "property")}
                  for symbol in kids(schematic, "symbol")]
        path = DEST/side/(side+".kicad_pcb")
        board = outputs[path]
        for field in fields:
            ref = field["Reference"]
            if ref.startswith("#"):
                continue
            anchor = f'(property "Reference" "{ref}"'
            if board.count(anchor) != 1:
                raise ValueError(f"Unknown footprint for {side} {ref}")
            for key in ("MPN", "LCSC"):
                if key in field:
                    value = json.dumps(field[key], ensure_ascii=False)
                    prop = (f'(property "{key}" {value} (at 0 0) (layer "F.Fab") (hide yes) '
                            f'(uuid "{uid(side+ref+"/"+key)}") (effects (font (size 1 1))))')
                    board = board.replace(anchor, prop+"\n\t\t"+anchor)
        outputs[path] = board
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    for path,data in build().items():
        if args.check:
            if path.read_text() != data:
                raise SystemExit(f"R5D drift: {path}")
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(data)
