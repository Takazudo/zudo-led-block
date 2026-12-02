"""Run the R5D manufacturing-source checks inside the pinned KiCad 10.0.8 image."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from native_gate.inner import board_facts, refill_copy
from r5d_connectivity import BASE, check, digest


def check_board(name, out):
    board = BASE / name / f"{name}.kicad_pcb"
    receipt = check(name, out)
    facts = board_facts(board)
    if facts["geometry"]["thickness_mm"] != 0.8:
        receipt["errors"].append("PCB thickness differs from 0.8 mm")

    drc_file = out / "drc.json"
    result = subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--schematic-parity",
                             "--exit-code-violations", "--format", "json", "-o", str(drc_file),
                             str(board)], stdout=sys.stderr)
    if result.returncode not in (0, 5):
        raise RuntimeError(f"{name} DRC exit {result.returncode}")
    drc = json.loads(drc_file.read_text())
    profile = json.loads((BASE.parents[1] / "verification/native_gate.json").read_text())
    for key in ("included_severities", "ignored_checks"):
        if drc[key] != profile["drc"][key]:
            receipt["errors"].append(f"unexpected DRC policy: {key}")
    if drc["kicad_version"] != profile["kicad_version"]:
        receipt["errors"].append("unexpected DRC tool version")
    for key in ("violations", "unconnected_items", "schematic_parity"):
        receipt[key] = len(drc[key])
        for item in drc[key]:
            receipt["errors"].append(f'{key}: {item["type"]}: {item["description"]}')
    if result.returncode and not receipt["errors"]:
        raise RuntimeError("DRC reported a violation without any diagnostic")

    # Use the same project/rules and basename in an isolated writable directory.
    isolated = out / "refill"
    isolated.mkdir()
    for path in board.parent.iterdir():
        if path.is_file():
            shutil.copyfile(path, isolated / path.name)
    copied = isolated / board.name
    refill_copy(copied, copied)
    after = board_facts(copied)
    receipt["zones"] = facts["zone_count"]
    for field in ("geometry_sha256", "zone_fill_sha256", "unconnected_pcbnew"):
        receipt["refill_" + field] = after[field]
        if facts[field] != after[field]:
            receipt["errors"].append(f"refill {field} differs: {facts[field]} -> {after[field]}")
    if digest(board) != receipt["pcb_sha256"]:
        raise RuntimeError(f"source board changed during {name} verification")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--board", choices=("left", "right", "controller"))
    args = parser.parse_args()
    if subprocess.check_output(["kicad-cli", "version"], text=True).strip() != "10.0.8":
        raise SystemExit("Expected KiCad 10.0.8")
    if args.board:
        args.out.mkdir(parents=True)
        result = check_board(args.board, args.out)
        (args.out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        return int(bool(result["errors"]))
    failed = False
    receipts = []
    for name in ("left", "right", "controller"):
        invocation = [sys.executable, __file__, "--board", name, "--out", str(args.out / name)]
        failed |= subprocess.run(invocation).returncode != 0
        path = args.out / name / "result.json"
        if path.is_file():
            receipts.append(json.loads(path.read_text()))
    (args.out / "connectivity.json").write_text(json.dumps(receipts, indent=2) + "\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
