"""Read-only R5D review inside the repository's digest-pinned KiCad container.

Run only the netlist export, connectivity extraction, and independent pin
comparison documented in engineering/a7/electronics/r5d/README.md.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from a7_jlc_package import parse_sexp, kids, kid, nums
from native_gate.evaluate import independent_parity, parse_netlist
from native_gate.inner import board_facts

BASE = Path(__file__).resolve().parents[1] / "engineering/a7/electronics/r5d"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def power_interface(name, facts, pcb_tree):
    """Cross-check actual pad coordinates and drill with the assembly datum."""
    if name=="right":
        return ["right board has an external port"] if "J3" in facts["pad_nets"] else []
    ref = "J3" if name=="left" else "J5"
    component = next(fp for fp in facts["geometry"]["footprints"] if fp["ref"]==ref)
    expected = ([(-2.1,37.42+i*2.54) for i in range(5)] if name=="left"
                else [(9.88-i*2.54,-13.5) for i in range(3)])
    nets = (["-12V_RAW","GND","GND","GND","+12V_RAW"] if name=="left"
            else ["+12V_RAW","GND","-12V_RAW"])
    side = "F" if name=="left" else "B"
    errors = []
    if component["side"]!=side or len(component["pads"])!=len(expected):
        errors.append(ref+" side or pad count")
    for number, net, x, y in component["pads"]:
        i = int(number)-1
        if not 0<=i<len(expected) or net.lstrip("/")!=nets[i] or any(
                abs(a-b)>1e-4 for a,b in zip((x,y),expected[i])):
            errors.append(ref+"."+number+" geometry or net")
    fp = next(f for f in kids(pcb_tree,"footprint") if any(
        p[1:3]==["Reference",ref] for p in kids(f,"property")))
    for pad in kids(fp,"pad"):
        if nums(kid(pad,"drill")) != [1.02] or nums(kid(pad,"size")) != [1.8,1.8]:
            errors.append(ref+"."+pad[1]+" drill or pad diameter")
    if name=="left":
        for i,net in enumerate(("+12V_RAW","GND","-12V_RAW"),1):
            if facts["pad_nets"].get(f"TP{i}",{}).get("1","").lstrip("/")!=net:
                errors.append(f"TP{i} continuity contract")
    return errors


def check_power_and_led_paths(name, pad_nets):
    """Functional port and protection contract, independent of schematic/PCB parity."""
    expected = {
        "J1": {"1": "GND", "2": "VLED", "3": "DATA_IN", "4": "DATA_OTHER"},
        "J2": {"1": "GND", "2": "VLED", "3": "DATA_OTHER", "4": "DATA_IN"},
    }
    if name == "controller":
        expected = {
            "J5": {"1": "+12V_RAW", "2": "GND", "3": "-12V_RAW"},
            "D1": {"1": "+12V_PROT", "2": "+12V_RAW"},
            "D2": {"1": "-12V_RAW", "2": "-12V_PROT"},
            "U2": {"2": "+12V_PROT", "3": "+12V_PROT", "4": "GND", "5": "BUCK_SW"},
            "L1": {"1": "BUCK_SW", "2": "+5V"},
            "U4": {"1": "+5V", "2": "GND", "6": "VLED"},
            "U6": {"2": "-12V_PROT", "5": "+12V_PROT"},
            "U1": {"12": "DATA_L_3V3", "13": "DATA_R_3V3"},
            "U5": {"2": "DATA_L_3V3", "3": "DATA_R_3V3", "4": "GND",
                   "6": "DATA_R_5V", "7": "DATA_L_5V", "8": "VLED"},
            "R14": {"1": "DATA_L_5V", "2": "DATA_L"},
            "R15": {"1": "DATA_R_5V", "2": "DATA_R"},
            "J3": {"1": "GND", "2": "VLED", "3": "DATA_L", "4": "DATA_R"},
        }
    return [
        f"{ref}.{pin}: expected {net}"
        for ref, pins in expected.items() for pin, net in pins.items()
        if pad_nets.get(ref, {}).get(pin, "").lstrip("/") != net
    ]


def check(name,out):
    prefix=BASE/name/name
    board=prefix.with_suffix(".kicad_pcb")
    sch=prefix.with_suffix(".kicad_sch")
    before=(digest(board),digest(sch))
    xml=out/(name+".xml")
    subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o",str(xml),str(sch)],check=True,stdout=sys.stderr)
    erc_file=out/(name+"-erc.json")
    erc=subprocess.run(["kicad-cli","sch","erc","--format","json","--severity-all",
                        "--exit-code-violations","-o",str(erc_file),str(sch)],stdout=sys.stderr)
    if erc.returncode not in (0,5):
        raise RuntimeError(f"{name} ERC exit {erc.returncode}")
    erc_items=[v for sheet in json.loads(erc_file.read_text())["sheets"] for v in sheet["violations"]]
    components,pins=parse_netlist(xml)
    facts=board_facts(board)
    errors=independent_parity(components,pins,facts,set())
    errors.extend("ERC "+v["type"]+": "+v["description"] for v in erc_items)
    sch_tree=parse_sexp(sch.read_text())
    sch_ids={}
    for symbol in kids(sch_tree,"symbol"):
        props={p[1]:p[2] for p in kids(symbol,"property")}
        sch_ids[props["Reference"]]=kid(symbol,"uuid")[1]
    pcb_tree=parse_sexp(board.read_text())
    errors.extend(check_power_and_led_paths(name, facts["pad_nets"]))
    errors.extend(power_interface(name,facts,pcb_tree))
    for fp in kids(pcb_tree,"footprint"):
        props={p[1]:p[2] for p in kids(fp,"property")}
        ref=props["Reference"]
        if ref in components:
            if fp[1]!=components[ref]["footprint"]:
                errors.append(ref+" footprint identity differs")
            path=kid(fp,"path")
            if not path or path[1].split("/")[-1]!=sch_ids.get(ref):
                errors.append(ref+" schematic UUID differs")
    if facts["unconnected_pcbnew"]:
        errors.append(f'{facts["unconnected_pcbnew"]} unconnected items')
    control=None
    if name=="left":
        # A generated R5D via is one direct child of the PCB. Balance the
        # expression so removing it cannot remove adjacent traces or graphics.
        raw=board.read_text()
        matches=[]
        for start in re.finditer(r"(?m)^[ \t]*\(via(?=\s)",raw):
            depth=0
            for token in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]',raw[start.start():]):
                depth += (token[0]=="(")-(token[0]==")")
                if depth==0:
                    stop=start.start()+token.end()
                    if kid(parse_sexp(raw[start.start():stop]),"net") in (
                            ["net","-12V_RAW"],["net","/-12V_RAW"]):
                        matches.append((start.start(),stop))
                    break
        if len(matches)!=1:
            errors.append("negative control expected exactly one negative rail via")
        else:
            first,last=matches[0]
            broken=out/"isolated-removed-via.kicad_pcb"
            broken.write_text(raw[:first]+raw[last:])
            control=board_facts(broken)["unconnected_pcbnew"]
            if not control:
                errors.append("removed negative via did not break connectivity")
    if (digest(board),digest(sch))!=before:
        errors.append("source hash changed")
    return {"board":name,"pcb_sha256":before[0],"schematic_sha256":before[1],
            "footprints":facts["footprint_count"],"tracks":facts["track_count"],"vias":facts["via_count"],
            "unconnected":facts["unconnected_pcbnew"],"pad_nets_checked":len(pins),
            "erc_violations":len(erc_items),"removed_via_control_unconnected":control,
            "stack_mm":facts["geometry"]["thickness_mm"],"errors":errors}


def main():
    if subprocess.check_output(["kicad-cli","version"],text=True).strip()!="10.0.8":
        raise SystemExit("Expected KiCad 10.0.8")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board",choices=("left","right","controller"))
    name=parser.parse_args().board
    if name:
        with tempfile.TemporaryDirectory() as tmp:
            result=check(name,Path(tmp))
        print(json.dumps(result,ensure_ascii=False))
        return int(bool(result["errors"]))
    # Each SWIG board parser and connectivity graph owns a fresh KiCad process.
    results=[]
    for name in ("left","right","controller"):
        child=subprocess.run([sys.executable,__file__,"--board",name],stdout=subprocess.PIPE,text=True)
        if not child.stdout.strip():
            raise RuntimeError(f"{name}: native extraction failed, exit {child.returncode}")
        result=json.loads(child.stdout)
        if child.returncode and not result["errors"]:
            raise RuntimeError(f"{name}: inconsistent result, exit {child.returncode}")
        results.append(result)
    print(json.dumps(results,ensure_ascii=False,indent=2))
    return int(any(item["errors"] for item in results))


if __name__=="__main__":
    sys.exit(main())
