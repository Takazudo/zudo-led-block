"""Draw a review-only copper overlay from the three R5D board sources."""
import argparse
from html import escape
from pathlib import Path

if __package__:
    from .a7_jlc_package import kid, kids, nums, parse_sexp, to_board
else:
    from a7_jlc_package import kid, kids, nums, parse_sexp, to_board

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "engineering/a7/electronics/r5d"
OUTPUT = ROOT / "preview/a7/r5d-boards.svg"
COLORS = {"F.Cu":"#af4933","B.Cu":"#2561a6","In1.Cu":"#706483","In2.Cu":"#3d866d"}


def xy(node, key):
    return nums(kid(node,key))[:2]


def line(a, b, color, width):
    return f'<path d="M {a[0]:g} {a[1]:g} L {b[0]:g} {b[1]:g}" stroke="{color}" stroke-width="{width:g}" stroke-linecap="round"/>'


def board_view(path):
    board = parse_sexp(path.read_text())
    copper, edges, points, annotations = [], [], [], []
    for seg in kids(board,"segment"):
        copper.append(line(xy(seg,"start"),xy(seg,"end"),COLORS[kid(seg,"layer")[1]],nums(kid(seg,"width"))[0]))
    for via in kids(board,"via"):
        x,y = xy(via,"at")
        copper.append(f'<circle cx="{x}" cy="{y}" r="{nums(kid(via,"size"))[0]/2}" fill="#795a30"/>')
    for fp in kids(board,"footprint"):
        ref = next(p[2] for p in kids(fp,"property") if p[1]=="Reference")
        at = nums(kid(fp,"at"))
        for pad in kids(fp,"pad"):
            x,y = to_board(at,*xy(pad,"at"))
            w,h = xy(pad,"size")
            angle = nums(kid(pad,"at"))[2:]
            shape = f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{min(w,h)/2 if pad[3] in ("oval","circle") else 0}"/>'
            net = kid(pad,"net")
            copper.append(f'<g transform="translate({x:g} {y:g}) rotate({-angle[0] if angle else 0:g})" fill="#a88038"><title>{escape(ref+"."+pad[1]+" "+(net[-1] if net else ""))}</title>{shape}</g>')
            drill = kid(pad,"drill")
            if drill:
                copper.append(f'<circle cx="{x:g}" cy="{y:g}" r="{nums(drill)[0]/2:g}" fill="white"/>')
        if fp[1].startswith("R5D:"):
            annotations.append(f'<text x="{at[0]+1:g}" y="{at[1]-.9:g}" font-size="1.2" fill="#1c2430">{escape(ref)}</text>')
    for graphic in board[1:]:
        if not isinstance(graphic,list) or not graphic[0].startswith("gr_"):
            continue
        if kid(graphic,"layer") != ["layer","Edge.Cuts"]:
            continue
        if graphic[0]=="gr_poly":
            seq = [nums(p) for p in kids(kid(graphic,"pts"),"xy")]
            seq.append(seq[0])
        elif graphic[0]=="gr_rect":
            (x,y),(u,v) = xy(graphic,"start"),xy(graphic,"end")
            seq = [(x,y),(u,y),(u,v),(x,v),(x,y)]
        elif graphic[0]=="gr_line":
            seq = [xy(graphic,"start"),xy(graphic,"end")]
        else:
            raise ValueError("Unsupported edge geometry: "+graphic[0])
        for a,b in zip(seq,seq[1:]):
            edges.append(line(a,b,"#172526",.16))
        points.extend(seq)
    min_x,min_y = map(min,zip(*points))
    max_x,max_y = map(max,zip(*points))
    return f'<svg x="0" y="7" width="38" height="105" viewBox="{min_x-2} {min_y-2} {max_x-min_x+4} {max_y-min_y+4}">'+''.join(copper+edges+annotations)+'</svg>'


def render():
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="870" height="880" viewBox="0 0 120 121"><title>R5D 配線・基板外形比較</title><rect width="120" height="121" fill="#faf9f5"/>']
    for i,(name,title) in enumerate([("left","左LED"),("right","右LED"),("controller","コントローラ")]):
        out.append(f'<g transform="translate({40*i+1} 0)"><text x="5" y="5" font-size="3">{title}</text>{board_view(BASE/name/(name+".kicad_pcb"))}</g>')
    out.append('<text x="4" y="116" font-size="2.1">配線の投影：表面は赤、裏面は青、内層は緑・紫。パッドは金、穴は白。製造用データではありません。</text></svg>\n')
    return ''.join(out)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    dest=OUTPUT
    svg=render()
    if args.check:
        if svg!=dest.read_text():
            raise SystemExit("R5D board preview drift")
    else:
        dest.write_text(svg)
