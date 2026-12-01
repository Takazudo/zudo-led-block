"""Generate R5D side and rear projections from nominal solids in CAD mm."""
import argparse
import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENG = ROOT / "engineering/a7"
OUTPUT = ROOT / "preview/a7/leaf-power.html"
CONTRACT = ENG / "electronics/leaf-power-r5.json"
COLORS = dict(board="#267e76", pin="#ad741c", plug="#7367a2", wire="#a44934",
              guide="#41659b", tool="#668795", land="#ab752c", mark="#fff", housing="#384458")


def validate(c):
    ext, j5 = c["external_from_red"], c["j5"]
    if ext != ["-12V", "GND", "GND", "GND", "+12V"] or j5 != ["+12V", "GND", "-12V"]:
        raise ValueError("端子配列")
    contacts = []
    for i, w in enumerate(c["wires"], 1):
        if w["j5"] != i or w["net"] != j5[i-1] or any(ext[k-1] != w["net"] for k in w["external"]):
            raise ValueError("ランド導通")
        contacts.extend(w["external"])
    if sorted(contacts) != list(range(1, 6)):
        raise ValueError("入力接点数")


def model(c, row):
    shapes = []
    lengths = []
    def box(name, material, x, y, z, dx, dy, dz):
        shapes.append((name, material, (x,y,z), (x+dx,y+dy,z+dz)))
    h = c["header"]
    p, s = h["pitch"], h["square"]
    hole_z = 30.5
    face = hole_z + h["bend_to_body"] + h["body_depth"]
    axis = 6.6 - h["body_height"]/2
    box("左LED基板", "board",6.6,22.5,19.4,.8,82.5,9)
    box("左張出し","board",6.6,56,28.4,.8,25,5.7)
    box(c["mark"],"mark",6.54,57.6,29.4,.06,.4,4.5)
    box("5P 絶縁体","housing",4.1,65-2.5*p,32,2.5,5*p,h["body_depth"])
    for n, net in enumerate(c["external_from_red"]):
        y = 65+(n-2)*p
        box(f"5P {n+1} {net} 脚","pin",axis-s/2,y-s/2,hole_z-s/2,6.6+h["tail_from_seat"]-axis+s/2,s,s)
        box(f"5P {n+1} {net} ピン","pin",axis-s/2,y-s/2,hole_z,s,s,face+h["exposed"]-hole_z)
    for i,w in enumerate(c["wires"]):
        box(w["land"],"land",6.55,74+i*2.3,30.7,.05,1.3,2.2)
    if row == "leaf":
        return shapes,lengths
    box("右LED基板","board",7.5,22.5,19.4,.8,82.5,9)
    box("ジャック基板・上端Y24","board",3.65,24,.2,.8,87.4,16.2)
    center = axis + (-1 if row=="outer" else 1)*p/2
    box("IDC 10P 参考外装","plug",center-3.5,56.31,face,7,17.38,6.9)
    for column in (-1,1):
        for contact in range(5):
            box(f"IDC 接点 {contact+1}", "pin",center+column*p/2-.32,65+(contact-2)*p-.32,face+6.89,.64,.64,.03)
    box("赤線側","mark",center-3.45,56.4,face+6.9,6.9,.5,.02)
    box("リボン直出し仮定","wire",center-3,58.65,face+6.92,6,12.7,10)
    box("上支持・前面から上キャップ","guide",6.3,19.2,0,2.3,2.6,19)
    box("下支持・スイッチ外側","guide",8,112.3,0,2.9,3.6,16.3)
    box("下支持・基板端受け","guide",3.65,111.4,.2,5.5,2.6,1)
    box("スイッチ工具空間","tool",4.45,109.95,3.85,1.9,19.05,6.3)
    # Projected guide rail attaches to bottom optical cap. The fork brackets
    # the free board faces at the lower tab corner, with 0.15 mm side play.
    box("ガイド背骨","guide",7.55,80,29.8,1.1,25,2)
    box("ガイド左爪","guide",5.35,80,29.8,1.1,2,2)
    box("ガイド連結","guide",5.35,81,29.8,3.3,1,2)
    jface = 35-h["bend_to_body"]-h["body_depth"]
    jaxis = 3.65-h["body_height"]/2
    box("J5 3P 絶縁体","housing",1.15,jface,5-p/2,2.5,h["body_depth"],3*p)
    for i,w in enumerate(c["wires"]):
        z = 5+(2-i)*p
        label = f'J5-{i+1} {w["net"]}'
        box(label+" 脚","pin",jaxis-s/2,35-s/2,z-s/2,3.65+h["tail_from_seat"]-jaxis+s/2,s,s)
        box(label+" ピン","pin",jaxis-s/2,jface-h["exposed"],z-s/2,s,35-jface+h["exposed"],s)
        end = jface-c["housing_reference"]["length"]
        box(label+" メス外装","housing",jaxis-1.2,end,z-1.2,2.4,14,2.4)
        ly = 74.65+i*2.3
        # Separate the three runs in Z; fold toward the panel above the cap.
        lane = 31.8
        lane_x = 3.4-i*1.2
        top = 12-i*1.45
        points = [(6.55,ly,lane),(lane_x,ly,lane),(lane_x,top,lane),
                  (lane_x,top,z),(jaxis,top,z),(jaxis,end,z)]
        lengths.append(round(sum(math.dist(a,b) for a,b in zip(points,points[1:])),2))
        for a,b in zip(points,points[1:]):
            lo = [min(m,n)-.45 for m,n in zip(a,b)]
            size = [abs(m-n)+.9 for m,n in zip(a,b)]
            box(label+" 線経路","wire",*lo,*size)
    return shapes,lengths


def intersects(a,b):
    return all(min(m,n)-max(x,y)>1e-6 for m,n,x,y in zip(a[3],b[3],a[2],b[2]))


def geometry_check(shapes):
    data = json.loads((ENG/"mechanical/exports/3hp/verification.json").read_text())
    obstacles = [(p["part"],"",p["bbox_min"],p["bbox_max"]) for p in data["parts"]
                 if p["part"] in {"left_diffuser","right_diffuser","right_leaf_pcb_A7"}]
    for part in shapes:
        if part[0] == "右LED基板":
            continue
        for obstacle in obstacles:
            if intersects(part,obstacle):
                raise ValueError(f"{part[0]} × {obstacle[0]}")
    # The union of each exported solid is contained in its CAD bounding box.
    # Disjoint boxes give a conservative no-contact result for these additions.
    retired = {"spine_PETG","controller_PicoBlade_mated","adapter_to_controller_power",
               "power_adapter_pcb_A5","adapter_C5665_keyed_header","adapter_PicoBlade_mated",
               "IDC_socket_REFERENCE_overlap6","IDC_ribbon_R3_side_exit_SCENARIO",
               "top_cap_spacer_A7","top_cap_screw_A7","M2_post_nut_top"}
    additions = [p for p in shapes if p[1] in {"pin","housing","wire","plug","land"} or p[0]=="左張出し"]
    for addition in additions:
        for base in data["parts"]:
            if base["part"] in retired or base["part"].endswith("_60.8"):
                continue
            if intersects(addition,(base["part"],"",base["bbox_min"],base["bbox_max"])):
                raise ValueError(f"{addition[0]} × {base['part']}")
    for i, a in enumerate(shapes):
        for b in shapes[i+1:]:
            if a[0] == b[0] or not intersects(a,b):
                continue
            if (a[1]==b[1]=="wire" or
                ("guide" in (a[1],b[1]) and any(k in {"wire","housing","plug","pin","tool"} for k in (a[1],b[1])))):
                raise ValueError(f"{a[0]} × {b[0]}")
    tool = next((p for p in shapes if p[1]=="tool"),None)
    if tool and any(intersects(tool,p) for p in shapes if p[1]=="guide"):
        raise ValueError("下支持 × 操作工具")


def projection(parts, axes, limits):
    a,b = axes
    x,y,w,h = limits
    out = [f'<svg role="img" aria-label="名目形状の投影" viewBox="{x} {y} {w} {h}">']
    for name,kind,lo,hi in parts:
        out.append(f'<rect x="{lo[a]}" y="{lo[b]}" width="{hi[a]-lo[a]}" height="{hi[b]-lo[b]}" fill="{COLORS[kind]}" opacity=".8"><title>{escape(name)}</title></rect>')
    return ''.join(out)+'</svg>'


def render(c):
    views = []
    for mode,label in [('leaf','左LED基板単体'),('outer','外側列'),('inner','内側列')]:
        parts,lengths = model(c,mode)
        geometry_check(parts)
        views.append(f'<section id="{mode}"><h2>{label}</h2><p>側面（右がラック奥） ／ 背面（上が赤線側）</p><div>'+
                     projection(parts,(2,1),(-2,8,56,123))+projection(parts,(0,1),(-1,54,17,29))+
                     '</div><p>'+escape(c["mark"])+'　白線をIDCの赤線に合わせる。</p></section>')
    return """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>R5D 電源の比較</title>
<style>body{max-width:55rem;margin:auto;padding:1rem;color:#203a38;background:#faf9f4;font:1rem/1.55 system-ui}section div{display:flex;height:29rem;background:#efeee7}svg{width:50%;height:100%}button{padding:.7rem;margin:.2rem}button[aria-pressed=true]{background:#254f49;color:white}</style>
<a href="./">A7 組立プレビュー</a><h1>左LED基板から給電する3HP候補</h1><p>R5D・デジタル設計候補。緑は基板、金は端子、紫はIDC、赤茶は線、青は支持。背面は5P周辺を拡大。</p>""" + ''.join(f'<button data-view="{mode}">{name}</button>' for mode,name in [('leaf','左LED基板単体'),('outer','10P 外側列'),('inner','10P 内側列')])+''.join(views)+f'<p>J5 は上向き、1＝+12 V、2＝GND、3＝−12 V。3本の経路中心線長（mm）は {lengths}。線径0.9 mmを仮定した直交経路。曲げ半径と端末余長は実測待ち。</p>'+"""
<script>const buttons=document.querySelectorAll('button');function show(id){for(const s of document.querySelectorAll('section'))s.hidden=s.id!==id;for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.view===id))}for(const b of buttons)b.onclick=()=>show(b.dataset.view);show('leaf')</script></html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    c = json.loads(CONTRACT.read_text())
    validate(c)
    page = render(c)
    if args.check:
        if OUTPUT.read_text()!=page:
            raise ValueError("R5D preview drift")
    else:
        OUTPUT.write_text(page)


if __name__ == "__main__":
    main()
