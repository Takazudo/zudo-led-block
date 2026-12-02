"""Cross-check editable PCB plan views against R5D assembly envelopes (no KiCad run)."""
import json
from pathlib import Path

from a7_jlc_package import kid, kids, nums, parse_sexp, to_board
from a7_leaf_power import CONTRACT, model

BASE = Path(__file__).resolve().parents[1] / "engineering/a7/electronics"


def point(x, y):
    return round(x, 5), round(y, 5)


def segment(a, b):
    return tuple(sorted((point(*a), point(*b))))


def perimeter(vertices):
    return {segment(a,b) for a,b in zip(vertices, vertices[1:]+vertices[:1])}


def edge_lines(board):
    edges = []
    for item in board:
        if not isinstance(item,list) or kid(item,"layer") != ["layer","Edge.Cuts"]:
            continue
        if item[0] != "gr_line":
            raise ValueError("Unexpected R5D Edge.Cuts primitive")
        edges.append(segment(nums(kid(item,"start")),nums(kid(item,"end"))))
    if len(set(edges)) != len(edges):
        raise ValueError("Duplicate Edge.Cuts")
    return set(edges)


def require(actual, expected, name):
    if actual != expected:
        raise ValueError(f"{name}: got {actual}, expected {expected}")


def parts(board):
    return {next(p[2] for p in kids(fp,"property") if p[1]=="Reference"):fp
            for fp in kids(board,"footprint")}


def pose(fp):
    return (fp[1],kid(fp,"layer"),nums(kid(fp,"at")),
            [(p[1],nums(kid(p,"at")),nums(kid(p,"size")),kid(p,"layers")) for p in kids(fp,"pad")])


def projected(bounds, board):
    _,_,lo,hi = bounds
    if board=="left":
        return (*point(28.4-hi[2],lo[1]-22.5),*point(28.4-lo[2],hi[1]-22.5))
    if board == "controller":
        return (*point(lo[2]-.2,lo[1]-48.5),*point(hi[2]-.2,hi[1]-48.5))
    raise ValueError("Missing PCB-to-assembly transform for "+board)


def fab_rects(fp, side):
    at = nums(kid(fp,"at"))
    rects = set()
    for rect in kids(fp,"fp_rect"):
        if kid(rect,"layer")[1] != side+".Fab":
            continue
        a,b = (nums(kid(rect,k)) for k in ("start","end"))
        corners = [to_board(at,x,y) for x in (a[0],b[0]) for y in (a[1],b[1])]
        xs,ys = zip(*corners)
        rects.add((*point(min(xs),min(ys)),*point(max(xs),max(ys))))
    return rects


def check_board(name, board, baseline, shapes):
    footprints = parts(board)
    old = parts(baseline)
    edges = edge_lines(board)
    outline = edge_lines(baseline)
    by_name = {p[0]:p for p in shapes}
    if name in ("left","right"):
        extra = {"J3","TP1","TP2","TP3"} if name=="left" else set()
        require(set(footprints),set(old)|extra,name+" component set")
        for ref,fp in old.items():
            old_id,layer,at,pads=pose(fp)
            # Reflect the body centres about u=4.5, preserving real footprint
            # handedness. Symmetric optical rows/SH4 remain centred at u=4.5.
            at[0]=9-at[0]
            require(pose(footprints[ref]),(old_id,layer,at,pads),name+" inherited "+ref)
        outline={segment((9-a[0],a[1]),(9-b[0],b[1])) for a,b in outline}
        if name == "right":
            require(edges,outline,"right outline")
            return
        # The four rectangular tab pieces define its outside and its key void.
        regions = sorted(projected(p,name) for p in shapes if p[0]=="左張出し")
        x0,y0 = min(r[0] for r in regions), min(r[1] for r in regions)
        x1,y1 = max(r[2] for r in regions), max(r[3] for r in regions)
        middle = sorted(r for r in regions if r[1]>y0 and r[3]<y1)
        if len(middle)!=2:
            raise ValueError("Expected one rectangular void in the left tab")
        a,b=middle
        require((a[1],a[3]),(b[1],b[3]),"key slot Y bounds")
        hole=perimeter([(a[2],a[1]),(b[0],b[1]),(b[0],b[3]),(a[2],a[3])])
        outline.remove(segment((x1,0),(x1,82.5)))
        outline.update(segment(p,q) for p,q in zip(
            [(x1,0),(x1,y0),(x0,y0),(x0,y1),(x1,y1)],
            [(x1,y0),(x0,y0),(x0,y1),(x1,y1),(x1,82.5)]))
        require(edges,outline|hole,"left profile and unplated key slot")
        for i,land in enumerate(("L+","L0","L−"),1):
            fp=footprints[f"TP{i}"]
            pad,=kids(fp,"pad")
            x,y=to_board(nums(kid(fp,"at")),*nums(kid(pad,"at"))[:2])
            w,h=nums(kid(pad,"size"))
            require((*point(x-w/2,y-h/2),*point(x+w/2,y+h/2)),projected(by_name[land],name),land+" copper")
            require(kid(pad,"layers")[1:],["F.Cu","F.Mask"],land+" face and mask")
        ref,body,side = "J3","5P 絶縁体","F"
        pins=[p for p in shapes if p[0].startswith("5P ") and p[0].endswith(" ピン")]
    else:
        for ref in ("J1","J2","SW1"):
            require(pose(footprints[ref]),pose(old[ref]),"controller retained "+ref)
        ext=projected(by_name["ジャック基板延長"],name)
        orig=projected(by_name["旧ジャック基板"],name)
        x,y,X,Y=ext[0],ext[1],ext[2],orig[3]
        require(edges,perimeter([(x,y),(X,y),(X,Y),(x,Y)]),"controller extended profile")
        ref,body,side="J5","J5 3P 絶縁体","B"
        pins=[p for p in shapes if p[0].startswith("J5-") and p[0].endswith(" ピン")]
    require(kid(footprints[ref],"layer")[1],side+".Cu",ref+" fitted face")
    bounds=projected(by_name[body],name)
    expected={bounds}
    require(len(pins),5 if name=="left" else 3,ref+" model pin count")
    for p in pins:
        x,y,X,Y=projected(p,name)
        # The model includes the bend. Fab graphics show the exposed post.
        expected.add((x,y,bounds[0],Y) if name=="left" else (x,y,X,bounds[1]))
    require(fab_rects(footprints[ref],side),expected,ref+" Fab body and mating direction")


def main():
    shapes,_=model(json.loads(CONTRACT.read_text()),"outer")
    for name in ("left","right","controller"):
        src="controller" if name=="controller" else "led_leaf"
        baseline=parse_sexp((BASE/src/(src+".kicad_pcb")).read_text())
        pcb=parse_sexp((BASE/"r5d"/name/(name+".kicad_pcb")).read_text())
        check_board(name,pcb,baseline,shapes)
        # Passing the old design, or selecting the wrong production leaf, must be rejected.
        substitutes = [("previous board", baseline)]
        if name in ("left", "right"):
            other = "right" if name == "left" else "left"
            wrong = parse_sexp((BASE/"r5d"/other/(other+".kicad_pcb")).read_text())
            substitutes.append(("opposite leaf", wrong))
        for description, substitute in substitutes:
            try:
                check_board(name, substitute, baseline, shapes)
            except ValueError:
                pass
            else:
                raise ValueError(f"{name}: {description} control escaped detection")
        if name=="left":
            # Mutate only the parsed board in memory. A moved slot must fail.
            edge=next(e for e in kids(pcb,"gr_line") if all(-2 < coord < 0 and 52 < y < 55
                for coord,y in (nums(kid(e,"start")),nums(kid(e,"end")))))
            kid(edge,"start")[1]="-0.9"
            try:
                check_board(name,pcb,baseline,shapes)
            except ValueError as exc:
                if "key slot" not in str(exc):
                    raise
            else:
                raise ValueError("Moved-slot control escaped detection")
        if name=="controller":
            j5=parts(pcb)["J5"]
            at=kid(j5,"at")
            if len(at)==3:
                at.append("180")
            else:
                at[3]=str(float(at[3])+180)
            try:
                check_board(name,pcb,baseline,shapes)
            except ValueError as exc:
                if "mating direction" not in str(exc):
                    raise
            else:
                raise ValueError("Reversed J5 control escaped detection")
    print("PASS R5D PCB plan views, assembly coordinates, old-board, swapped-leaf, moved-slot and reversed-J5 controls")


if __name__=="__main__":
    main()
