"""Build isolated editable R5D leaf boards from the pinned, routed 0.8 mm A7 leaf.

Left assembly: board x = Z - 19.4, y = Y - 22.5; front copper faces -X.
Right reuses the routed outline and is installed upside down as in the A7 model.
No KiCad zone operation or manufacturing file generation is involved.
"""
import argparse
import hashlib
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
            f'(uuid "{uid(label)}") (effects (font (size {size} {size}) (thickness 0.1))))')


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
                ("body","F.Fab",(1.5,-1.27),(4.04,11.43),.1),
                ("courtyard","F.CrtYd",(-1.15,-1.52),(10.29,11.68),.05)]:
            parts.append(f'(fp_rect (start {point(start)}) (end {point(end)}) '
                         f'(stroke (width {width}) (type default)) (fill no) '
                         f'(layer "{layer}") (uuid "{uid(key+label)}"))')
        for i in range(5):
            y = i*2.54
            parts.append(f'(fp_rect (start 4.04 {fmt(y-.32)}) (end 10.04 {fmt(y+.32)}) '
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


def protect_return_crossings(board):
    # The old rear board edge is now inside the left outline. The original optical
    # clear mask stripe otherwise exposes both added return traces at the seam.
    def split(match):
        block = match.group()
        if '(start 8.8 -0.025)' not in block or '(end 9.025 82.525)' not in block or '(layer "F.Mask")' not in block:
            return block
        pieces = []
        for low,high in [(-.025,39.46),(40.46,55.45),(56.45,82.525)]:
            piece = block.replace('(start 8.8 -0.025)',f'(start 8.8 {low})')
            piece = piece.replace('(end 9.025 82.525)',f'(end 9.025 {high})')
            pieces.append(re.sub(r'\(uuid "[^"]+"\)',f'(uuid "{uid("mask"+str(low))}")',piece))
        return '\n'.join(pieces)
    return re.sub(r'\t\(gr_rect\n.*?\n\t\)',split,board,flags=re.S)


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
    outputs[DEST/"right/right.kicad_pcb"] = append(source,[text("R5D-R",(8.45,42),.55,90)])
    board = protect_return_crossings(source)
    rear_edge = r'\t\(gr_line\n\t\t\(start 9 0\)\n\t\t\(end 9 82.5\).*?\n\t\)'
    board,count = re.subn(rear_edge,"",board,flags=re.S)
    if count != 1:
        raise ValueError("Expected one continuous A7 leaf rear edge")
    nodes = []
    for outline in [
            [(9,0),(9,33.5),(14.7,33.5),(14.7,58.5),(9,58.5),(9,82.5)],
            [(9.7,53.6),(10.85,53.6),(10.85,54.4),(9.7,54.4),(9.7,53.6)]]:
        for a,b in zip(outline,outline[1:]):
            nodes.append(geometry_line('gr_line','Edge.Cuts',a,b,.05))
    nodes.append(footprint("PH_1x05_RA","J3",(11.1,37.42),INPUT_NETS))
    for i, (y,net) in enumerate([(52.15,POSITIVE),(54.45,GROUND),(56.75,NEGATIVE)],1):
        nodes.append(footprint("SolderLand",f"TP{i}",(12.4,y),[net]))
    nodes.extend([text("R5D-L",(8.45,42),.55,90),
                  text("RED STRIPE −12V",(9.65,40.15),.65,90),
                  geometry_line("gr_line","F.SilkS",(10.0,35.3),(14.5,35.3),.24)])
    nodes.extend(tracks(POSITIVE,"F.Cu",[(11.1,47.58),(12.4,48.88),(12.4,52.15)]))
    nodes.extend(tracks(GROUND,"F.Cu",[(8.45,39.96),(11.1,39.96),(11.1,42.5),(11.1,45.04)]))
    nodes.extend(tracks(GROUND,"F.Cu",[(8.45,55.95),(10.4,55.95),(11.9,54.45),(12.4,54.45)]))
    # Keep the hand-solder land continuous: the transition via sits outside its wettable face.
    nodes.extend(tracks(NEGATIVE,"B.Cu",[(11.1,37.42),(13.95,40.27),(13.95,56.75)]))
    nodes.append(f'(via (at 13.95 56.75) (size 0.65) (drill 0.30) (layers "F.Cu" "B.Cu") '
                 f'(net "{NEGATIVE}") (uuid "{uid("raw negative via")}"))')
    nodes.extend(tracks(NEGATIVE,"F.Cu",[(13.95,56.75),(12.4,56.75)]))
    outputs[DEST/"left/left.kicad_pcb"] = append(board,nodes)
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
