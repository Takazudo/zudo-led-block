"""Generate R5D side and rear projections from nominal solids in CAD mm."""
import argparse
import json
import math
import struct
from functools import lru_cache
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENG = ROOT / "engineering/a7"
OUTPUT = ROOT / "preview/a7/leaf-power.html"
# Assembly Y/Z and finished NPTH diameter in mm. Board coordinates follow
# the left-board transform in r5d_geometry_check; the tooling axis is X.
KEY_HOLE = (76.5, 29.675, 1.4)
KEY_DIAMETER = 1.1
KEY_PIN = "絶縁ガイド軸方向キー"
BORED_PARTS = {"左張出し", "ガイド受け"}
CONTRACT = ENG / "electronics/leaf-power-r5.json"
COLORS = dict(board="#267e76", pin="#ad741c", plug="#7367a2", wire="#a44934",
              guide="#41659b", tool="#668795", land="#ab752c", mark="#fff", housing="#384458")


RETIRED = {"spine_PETG","controller_PicoBlade_mated","adapter_to_controller_power",
               "power_adapter_pcb_A5","adapter_C5665_keyed_header","adapter_PicoBlade_mated",
               "IDC_socket_REFERENCE_overlap6","IDC_ribbon_R3_side_exit_SCENARIO",
               "top_cap_spacer_A7","top_cap_screw_A7","M2_post_nut_top"}


def validate(c):
    ext, j5 = c["external_from_red"], c["j5"]
    if ext != ["-12V", "GND", "GND", "GND", "+12V"] or j5 != ["+12V", "GND", "-12V"]:
        raise ValueError("端子配列")
    h = c["header"]
    if not h["square"]*math.sqrt(2) < h["hole"] < h["pad_design_diameter"] < h["pitch"]:
        raise ValueError("ピン・穴・パッド")
    contacts = []
    for i, w in enumerate(c["wires"], 1):
        if w["land"] != ["L+","L0","L−"][i-1] or w["j5"] != i or w["net"] != j5[i-1] or any(ext[k-1] != w["net"] for k in w["external"]):
            raise ValueError("ランド導通")
        contacts.extend(w["external"])
    if sorted(contacts) != list(range(1, 6)):
        raise ValueError("入力接点数")


def rounded_route(points, radius=1.5):
    """Sample quarter-circle bends; limit tangent setbacks on short segments."""
    result = [points[0]]
    for a,b,c in zip(points,points[1:],points[2:]):
        incoming, outgoing = math.dist(a,b), math.dist(b,c)
        r = min(radius,incoming/2,outgoing/2)
        u = [(m-n)/incoming for m,n in zip(b,a)]
        v = [(m-n)/outgoing for m,n in zip(c,b)]
        for step in range(9):
            angle = math.pi/2*step/8
            result.append(tuple(b[k]+r*((math.sin(angle)-1)*u[k]+
                                        (1-math.cos(angle))*v[k]) for k in range(3)))
    return result + [points[-1]]


@lru_cache(maxsize=1)
def protection_diode_envelopes():
    """Use placed PCB courtyards; 1.5 mm above F copper is a study allowance."""
    if __package__:
        from .a7_jlc_package import board_facts
    else:
        from a7_jlc_package import board_facts
    board = ENG/"electronics/r5d/controller/controller.kicad_pcb"
    diodes = []
    for fp in board_facts(board)["footprints"]:
        if fp["ref"] not in ("D1","D2"):
            continue
        if fp["layer"] != "F.Cu" or not fp["courtyard"]:
            raise ValueError("D1/D2 placement or courtyard changed")
        zs,ys=zip(*fp["courtyard"])
        diodes.append((fp["ref"]+" 保護ダイオード","housing",4.45,
                       min(ys)+48.5,min(zs)+.2,1.5,max(ys)-min(ys),max(zs)-min(zs)))
    if len(diodes)!=2:
        raise ValueError("Missing protection diodes")
    return diodes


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
    box("ジャック基板延長","board",3.65,24,.2,.8,24.5,16.2)
    box("旧ジャック基板","board",3.65,48.5,.2,.8,62.9,16.2)
    center = axis + (-1 if row=="outer" else 1)*p/2
    box("IDC 10P 参考外装","plug",center-3.5,56.31,face,7,17.38,6.9)
    for column in (-1,1):
        for contact in range(5):
            box(f"IDC 接点 {contact+1} 挿入域", "pin",center+column*p/2-.32,65+(contact-2)*p-.32,face,.64,.64,h["exposed"])
    box("赤線側","mark",center-3.45,56.4,face+6.9,6.9,.5,.02)
    box("リボン直出し仮定","wire",center-3,58.65,face+6.92,6,12.7,10)
    # Four rails leave a through opening around the installed M2 head/nut.
    # A 3 mm bearing plate clamps the upper post under the retained front M2
    # nut. Model the clear 2.4 mm opening, not a block through the screw.
    for x in (4.95,8.65):
        box("上支持・M2座", "guide",x,18,0,1.3,5,3)
    for y in (18,21.7):
        box("上支持・M2座", "guide",6.25,y,0,2.4,1.3,3)
    box("上支持・縦壁","guide",4.25,17.4,0,.7,6.2,17)
    # Slide the retained M2 nut in from +X; two flats constrain its rotation.
    for z,dz in ((0,3),(4.9,12.1)):
        box("上支持・縦壁","guide",9.95,17.4,z,.7,6.2,dz)
    for y in (18,22.6):
        box("上支持・ナットガイド","guide",4.94,y,2.99,5.71,.41,2.01)
    for y in (17.4,23.0):
        box("上支持・横壁","guide",4.95,y,0,5,.6,17)
    box("上支持・上キャップ受け","guide",4.25,18.1,17,.7,3.7,2)
    box("上支持・延長基板端受け","guide",3.45,23.6,.2,3.5,.4,2.6)
    box("下支持・スイッチ外側","guide",8,112.3,0,2.9,3.6,16.3)
    box("下支持・基板端受け","guide",3.65,111.4,.2,5.5,2.6,1)
    box("下支持・キャップ脚","guide",7.0,106.3,15.4,.8,.65,2.6)
    box("下支持・キャップ梁","guide",7.0,106.3,15.4,2.5,7.5,.9)
    box("スイッチ工具空間","tool",4.45,109.95,3.85,1.9,19.05,6.3)
    # Projected guide rail attaches to bottom optical cap. The fork brackets
    # the free board faces at the lower tab corner, with 0.15 mm side play.
    # The key enters along +X *after* the board is seated. Its removable
    # cheek bolts below the board; the coaxial round bore takes lateral load.
    box("ガイド背骨","guide",7.55,77.3,29.05,1.1,26.5,1.3)
    box("ガイド・下キャップ受け","guide",7.55,103.8,29.8,1.1,1.2,.55)
    box("ガイド受け","guide",7.55,75.2,28.45,1.1,2.5,2.55)
    box("ガイド左爪","guide",5.35,75.7,28.95,1.1,7.1,1.5)
    cy,cz,_ = KEY_HOLE
    box(KEY_PIN,"guide",5.35,cy-KEY_DIAMETER/2,cz-KEY_DIAMETER/2,
        3.3,KEY_DIAMETER,KEY_DIAMETER)
    box("キー着脱板","guide",5.35,81.4,28.9,2.2,6.2,5.2)
    box("ガイド締結ボス","guide",7.55,81.4,28.9,4,6.2,5.2)
    # The two longitudinal stops span both 2x5 row choices. They reach the
    # back face of the reference housing before an offset pin can engage.
    box("IDCガード・台座","guide",7.55,77.4,29.05,4.35,1.2,1.3)
    box("IDCガード・柱","guide",10.7,77.4,29.05,1.2,1.2,7.95)
    box("IDCガード・梁","guide",10.7,54.8,35,1.2,23.4,2)
    for y in (54.8,74.0):
        box("IDC端ストッパー","guide",4.6,y,35,7.3,1.2,6.44)
    for envelope in protection_diode_envelopes():
        box(*envelope)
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
        points = rounded_route(points)
        lengths.append(round(sum(math.dist(a,b) for a,b in zip(points,points[1:])),2))
        for a,b in zip(points,points[1:]):
            lo = [min(m,n)-.45 for m,n in zip(a,b)]
            size = [abs(m-n)+.9 for m,n in zip(a,b)]
            box(label+" 線経路","wire",*lo,*size)
    return shapes,lengths


def intersects(a,b):
    return all(min(m,n)-max(x,y)>1e-6 for m,n,x,y in zip(a[3],b[3],a[2],b[2]))


@lru_cache(maxsize=1)
def sh4_triangles():
    """Bounds of each triangle from the unchanged CAD-exported SH4 solid."""
    path = ENG / "mechanical/exports/3hp/zudo_led_block_A7_3hp_assembled.glb"
    with path.open("rb") as stream:
        stream.seek(12)
        length, _ = struct.unpack("<II",stream.read(8))
        doc = json.loads(stream.read(length))
        stream.read(8)
        buf = stream.read()
    def read(index):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        fmt = "<"+{5126:"f",5123:"H",5125:"I"}[accessor["componentType"]]*{"VEC3":3,"SCALAR":1}[accessor["type"]]
        offset = view.get("byteOffset",0)+accessor.get("byteOffset",0)
        stride = view.get("byteStride",struct.calcsize(fmt))
        return [struct.unpack_from(fmt,buf,offset+i*stride) for i in range(accessor["count"])]
    node = next(n for n in doc["nodes"] if n["name"]=="controller_to_left_leaf_sh4")
    triangles = []
    for primitive in doc["meshes"][node["mesh"]]["primitives"]:
        vertices = read(primitive["attributes"]["POSITION"])
        indices = read(primitive["indices"])
        for i in range(0,len(indices),3):
            xyz = list(zip(*(vertices[k[0]] for k in indices[i:i+3])))
            triangles.append(("SH4","wire",list(map(min,xyz)),list(map(max,xyz))))
    return triangles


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
    additions = [p for p in shapes if p[1] in {"pin","housing","wire","plug","land","guide"} or p[0] in {"左張出し","ジャック基板延長"}]
    for addition in additions:
        for base in data["parts"]:
            if base["part"] in RETIRED or base["part"].endswith("_60.8"):
                continue
            # The wide head is outside the panel. Only the Ø2 shank passes
            # through the new bearing plate (build_a7_mechanical.py).
            if addition[0]=="上支持・M2座" and base["part"]=="M2_front_screw_20.5":
                if intersects(addition,("M2 shank","",(6.45,19.5,-2.3),(8.45,21.5,5.7))):
                    raise ValueError("上支持 × M2")
                continue
            if intersects(addition,(base["part"],"",base["bbox_min"],base["bbox_max"])):
                if base["part"]=="controller_to_left_leaf_sh4" and not any(intersects(addition,t) for t in sh4_triangles()):
                    continue
                raise ValueError(f"{addition[0]} × {base['part']}")
    for i, a in enumerate(shapes):
        for b in shapes[i+1:]:
            if a[0] == b[0] or not intersects(a,b):
                continue
            if {a[1],b[1]} & {"wire"} and {a[1],b[1]} & {"housing","pin","plug"}:
                housing,wire = (b,a) if a[1]=="wire" else (a,b)
                if housing[0].endswith("メス外装") and housing[0].split()[0]==wire[0].split()[0]:
                    continue
                if housing[0]=="IDC 10P 参考外装" and wire[0]=="リボン直出し仮定":
                    continue
                raise ValueError(f"{a[0]} × {b[0]}")
            if (a[1]==b[1]=="wire" or
                ("guide" in (a[1],b[1]) and any(k in {"wire","housing","plug","pin","tool"} for k in (a[1],b[1])))):
                raise ValueError(f"{a[0]} × {b[0]}")
    tool = next((p for p in shapes if p[1]=="tool"),None)
    if tool and any(intersects(tool,p) for p in shapes if p[1]=="guide"):
        raise ValueError("下支持 × 操作工具")


KEY_PIECES = {"ガイド左爪", "絶縁ガイド軸方向キー", "キー着脱板"}


def key_fits(pin, offset_y=0, offset_z=0):
    _,_,lo,hi = pin
    if not math.isclose(hi[1]-lo[1],hi[2]-lo[2],abs_tol=1e-8):
        raise ValueError("キー断面の直径")
    y,z,diameter = KEY_HOLE
    distance = math.hypot((lo[1]+hi[1])/2+offset_y-y, (lo[2]+hi[2])/2+offset_z-z)
    return distance+(hi[1]-lo[1])/2 < diameter/2


def check_removable_key(parts):
    # Slide the cheek out to -X until the end of its key clears the PCB.
    # Test the entire continuous swept box of every moving solid.
    fixed = [p for p in parts if p[0] not in KEY_PIECES]
    for piece in (p for p in parts if p[0] in KEY_PIECES):
        name,kind,lo,hi = piece
        sweep = (name,kind,(lo[0]-5,lo[1],lo[2]),hi)
        for other in fixed:
            if name == KEY_PIN and other[0] in BORED_PARTS and key_fits(piece):
                continue
            if intersects(sweep,other):
                raise ValueError(f"キー着脱経路 {name} × {other[0]}")


def check_key_and_contacts(parts, mode):
    check_removable_key(parts)
    key = next(p for p in parts if p[0]==KEY_PIN)
    for dz in (-.16,-.14,0,.14,.16):
        if key_fits(key,offset_z=dz) != (abs(dz)<.15):
            raise ValueError("ガイド軸方向の受け")
    pins = [p for p in parts if p[0].startswith("5P ") and p[0].endswith("ピン")]
    contacts = [p for p in parts if p[0].startswith("IDC 接点")]
    selected = contacts[5:] if mode=="outer" else contacts[:5]
    for pin,socket in zip(pins,selected,strict=True):
        if any(abs((pin[2][i]+pin[3][i])-(socket[2][i]+socket[3][i]))>1e-6 for i in (0,1)):
            raise ValueError("IDC嵌合列とピン中心")
        if abs(socket[2][2] - 34.54)>1e-6 or abs(pin[3][2] - socket[3][2])>1e-6:
            raise ValueError("IDCピン挿入域")
    housing = next(p for p in parts if p[0]=="IDC 10P 参考外装")
    stops = [p for p in parts if p[0]=="IDC端ストッパー"]
    tip = max(p[3][2] for p in pins)
    for shift in (-2.54,2.54):
        # Translate until the housing front reaches the furthest pin tip.
        moved = (housing[0],housing[1],(housing[2][0],housing[2][1]+shift,tip),
                 (housing[3][0],housing[3][1]+shift,tip+housing[3][2]-housing[2][2]))
        if not any(intersects(moved,stop) for stop in stops):
            raise ValueError("IDC 1ピッチずれを阻止できない")
    if len(pins)!=5 or len(contacts)!=10:
        raise ValueError("IDC接点数")


def cable_map(c,reverse=False,shift=0):
    source = c["external_from_red"][::-1] if reverse else c["external_from_red"]
    return [source[i+shift] if 0<=i+shift<len(source) else None for i in range(5)]


def insertion_check(parts):
    """Test the whole axial translation of the reference IDC and loose J5 ends."""
    for name, kind, lo, hi in parts:
        if name == "IDC 10P 参考外装":
            sweep = (name+" 挿抜", kind, lo, (hi[0], hi[1], hi[2]+20))
        elif name.endswith("メス外装"):
            sweep = (name+" 挿抜",kind,(lo[0],lo[1]-10,lo[2]),hi)
        else:
            continue
        # The moving connector's own wires and mating pins travel/engage by design.
        fixed = [p for p in parts if p[1] in {"guide","tool","board"}]
        geometry_check(fixed+[sweep])
        if any(intersects(sweep,p) for p in fixed):
            raise ValueError(name+" 挿抜経路")


def detail(parts):
    """Oblique projection of the power input. Each face uses the same CAD solid."""
    faces = []
    for name,kind,lo,hi in parts:
        if not (56 <= lo[1] <= 80 and kind in {"board","land","pin","housing","plug","mark"}):
            continue
        x,y,z = lo
        X,Y,Z = hi
        visible = [[(x,y,z),(x,Y,z),(x,Y,Z),(x,y,Z)],
                   [(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],
                   [(x,y,z),(X,y,z),(X,y,Z),(x,y,Z)]]
        for face in visible:
            projected = " ".join(f"{a+.7*c:.2f},{b-.22*c+.25*a:.2f}" for a,b,c in face)
            depth = sum(-a-b+c for a,b,c in face)/4
            faces.append((depth,f'<polygon points="{projected}" fill="{COLORS[kind]}" stroke="#25332f" stroke-width=".08"><title>{escape(name)}</title></polygon>'))
    return '<svg role="img" aria-label="5P入力の斜視図" viewBox="19 45 26 34">'+''.join(face for _,face in sorted(faces))+'</svg>'


def projection(parts, axes, limits):
    a,b = axes
    x,y,w,h = limits
    out = [f'<svg role="img" aria-label="名目形状の投影" viewBox="{x} {y} {w} {h}">']
    for name,kind,lo,hi in parts:
        out.append(f'<rect x="{lo[a]}" y="{lo[b]}" width="{hi[a]-lo[a]}" height="{hi[b]-lo[b]}" fill="{COLORS[kind]}" opacity=".8"><title>{escape(name)}</title></rect>')
    if axes==(2,1):
        y,z,d = KEY_HOLE
        out.append(f'<circle cx="{z}" cy="{y}" r="{d/2}" fill="#efeee7"><title>非めっき丸穴</title></circle>')
        if any(p[0]==KEY_PIN for p in parts):
            out.append(f'<circle cx="{z}" cy="{y}" r="{KEY_DIAMETER/2}" fill="{COLORS["guide"]}"><title>丸キー</title></circle>')
        out.append('<text x="29.45" y="59" fill="white" font-size=".65" transform="rotate(90 29.45 59)">RED STRIPE −12V</text>')
    return ''.join(out)+'</svg>'


def render(c):
    views = []
    verification = json.loads((ENG/"mechanical/exports/3hp/verification.json").read_text())
    scene = {"keyHole":KEY_HOLE, "hole":c["header"]["hole"],"pad":c["header"]["pad_design_diameter"],"colors":COLORS,"retired":sorted(RETIRED),
             "nodes":[p["part"] for p in verification["parts"]],"modes":{}}
    for mode,label in [('leaf','左LED基板単体'),('outer','外側列'),('inner','内側列')]:
        parts,lengths = model(c,mode)
        geometry_check(parts)
        insertion_check(parts)
        if mode != "leaf":
            check_key_and_contacts(parts, mode)
        scene["modes"][mode] = parts
        views.append(f'<section id="{mode}"><h2>{label}</h2><p>側面（右がラック奥）／ 背面（上が赤線側）／ 5P斜視</p><div>'+
                     projection(parts,(2,1),(-2,8,56,123))+projection(parts,(0,1),(-1,54,17,29))+detail(parts)+
                     '</div><p>'+escape(c["mark"])+'　白線をIDCの赤線に合わせる。</p></section>')
    return """<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>R5D 電源の比較</title>
<style>body{max-width:55rem;margin:auto;padding:1rem;color:#203a38;background:#faf9f4;font:1rem/1.55 system-ui}section div{display:flex;height:29rem;background:#efeee7}svg{width:33.33%;height:100%}button{padding:.7rem;margin:.2rem}button[aria-pressed=true]{background:#254f49;color:white}</style>
<a href="./">A7 組立プレビュー</a><h1>左LED基板から給電する3HP候補</h1><p>R5D・デジタル設計候補。緑は基板、金は端子、紫はIDC、赤茶は線、青は支持。背面は5P周辺を拡大。</p>""" + ''.join(f'<button data-view="{mode}">{name}</button>' for mode,name in [('leaf','左LED基板単体'),('outer','10P 外側列'),('inner','10P 内側列')])+''.join(views)+f'<p>J5 は上向き、1＝+12 V、2＝GND、3＝−12 V。3本の経路中心線長（mm）は {lengths}。線径0.9 mm、曲げ半径は最大1.5 mmの仮定。手持ち線材の許容半径と端末余長は実測待ち。</p>'+"""
<details id="copper"><summary>KiCad基板3枚の配線図</summary><a href="./r5d-boards.svg" aria-label="配線図を原寸で開く"><img src="./r5d-boards.svg" width="870" height="880" style="max-width:100%;height:auto" alt="3枚の基板ソースから描いた表裏・内層配線、端子と穴の比較"></a></details><button id="start3d">実モデルで回転・拡大</button><div id="model3d" style="height:min(70vh,40rem)" hidden></div><p role="status" id="state"></p>
<script type="application/json" id="solids">""" + json.dumps(scene,ensure_ascii=False,separators=(',',':')) + """</script>
<script>let active='leaf',update;const buttons=document.querySelectorAll('button[data-view]');function show(id){active=id;if(update)update(id);for(const s of document.querySelectorAll('section'))s.hidden=s.id!==id;for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.view===id))}for(const b of buttons)b.onclick=()=>show(b.dataset.view);show('leaf');
const start=document.getElementById('start3d'),host=document.getElementById('model3d'),statusText=document.getElementById('state');
start.onclick=async()=>{start.disabled=true;host.hidden=false;statusText.textContent='読み込み中';try{const {openLeafPower}=await import('./scene.js');update=await openLeafPower(host,JSON.parse(document.getElementById('solids').textContent),()=>active);statusText.textContent='3D表示中。ドラッグで回転、ホイールで拡大。'}catch{host.hidden=true;start.disabled=false;statusText.textContent='3Dを読み込めません。上の投影図で確認できます。'}};
</script></html>
"""


def support_scad(contract):
    """Build the shop geometry from the same solids used by the clearance tests."""
    def fmt(values):
        return "[" + ",".join(f"{v:.3f}" for v in values) + "]"

    shapes,_ = model(contract,"inner")
    lines = [
        '// A7-3HP-R5D: millimetres in assembly coordinates.',
        '// Regenerate using python3 scripts/a7_leaf_power.py.',
        '// See leaf-power-r5.md for the three OpenSCAD export commands.',
        'part = "lower"; // [upper,lower,key]',
        f'pin_d = {KEY_DIAMETER}; // [0.90:0.05:1.10] fit coupon or replacement key',
        'assert(pin_d >= 0.9 && pin_d <= 1.1,"key diameter outside trial range");',
        '$fn = 48;',
        f'module key_bore() {{ translate([7.45,{KEY_HOLE[0]},{KEY_HOLE[1]}])',
        f'    rotate([0,90,0]) cylinder(h=1.3,d={KEY_HOLE[2]}); }}',
        'module clamp_bore() {',
        '    translate([4.5,84.5,31.5]) rotate([0,90,0]) cylinder(h=8,d=1.8);',
        '}',
        'module nut_pocket() {',
        '    // M1.6 rear-entry pocket, 3.2 mm AF + 0.2 mm clearance.',
        '    translate([9.75,84.5,31.5]) rotate([0,90,0])',
        '        cylinder(h=2,d=3.4/cos(30),$fn=6);',
        '}',
    ]
    for group in ('upper','lower','key'):
        lines.extend([f'module {group}() {{','  difference() {','    union() {'])
        if group == 'upper':
            lines.extend(['      // Retain the cap above Z19; the earlier adapter boss is obsolete.',
                          '      intersection() {',
                          '        import("exports/3hp/top_leaf_adapter_cap.stl");',
                          '        translate([-1,10,19.001]) cube([17,25,16]);',
                          '      }'])
        if group == 'lower':
            lines.append('      import("exports/3hp/bottom_leaf_cap.stl");')
        for name,kind,low,high in shapes:
            if kind != 'guide':
                continue
            expected = 'upper' if name.startswith('上支持') else 'key' if name in KEY_PIECES else 'lower'
            if expected != group:
                continue
            lo,hi=list(low),list(high)
            # Provide positive overlap at the two STL union interfaces only.
            if name in ('下支持・キャップ脚','上支持・上キャップ受け'):
                hi[2] += .05
            if name == 'ガイド・下キャップ受け':
                lo[2] -= .05

            if name == KEY_PIN:
                lines.append(f'      translate({fmt([lo[0],KEY_HOLE[0],KEY_HOLE[1]])}) '
                             f'rotate([0,90,0]) cylinder(h={hi[0]-lo[0]:.3f},d=pin_d);')
                continue
            size = [b-a for a,b in zip(lo,hi)]
            lines.append(f'      translate({fmt(lo)}) cube({fmt(size)});  // {name}')
        lines.append('    }')
        if group in ('lower','key'):
            lines.append('    clamp_bore();')
        if group == 'lower':
            lines.extend(['    nut_pocket();','    key_bore();'])
        lines.extend(['  }','}'])
    lines.extend(['if (part == "upper") upper();','else if (part == "lower") lower();',
                  'else if (part == "key") key();','else assert(false,"unknown support part");'])
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    c = json.loads(CONTRACT.read_text())
    validate(c)
    page = render(c)
    scad = ENG/"mechanical/r5d-support.scad"
    printable = support_scad(c)
    if args.check:
        if scad.read_text()!=printable:
            raise ValueError("R5D support CAD drift")
        if OUTPUT.read_text()!=page:
            raise ValueError("R5D preview drift")
    else:
        OUTPUT.write_text(page)
        scad.write_text(printable)


if __name__ == "__main__":
    main()
