#!/usr/bin/env python3
"""Re-open both ZIPs and compare every plotted electrical layer in board coordinates.

Install engineering/a7/verification/optical/tools/requirements.lock first.
The panel's only extra copper/mask objects may be its three circular fiducials.
The native exporter separately verifies source/copy outlines, slots and hole geometry.
"""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import zipfile

from gerbonara import GerberFile
from gerbonara.utils import MM

from r5d_package import BOARDS, HAND, LANDS, R5D, ROOT, board_plan, jlc, panel


def rounded(value):
    if isinstance(value, float):
        return round(value, 5)
    if isinstance(value, (list, tuple)):
        return tuple(rounded(v) for v in value)
    return value


def primitives(data, offset, fiducials):
    gerber = GerberFile.from_string(data.decode('ascii'))
    fn = gerber.file_attrs['.FileFunction']
    counts = Counter()
    found = []
    for obj in gerber.objects:
        for p in obj.to_primitives(MM):
            if type(p).__name__ == 'Circle' and (round(p.x, 4), round(-p.y, 4), round(p.r * 2, 4)) in fiducials:
                found.append((round(p.x, 4), round(-p.y, 4), round(p.r * 2, 4)))
        obj.offset(-offset[0], offset[1], MM)
        for p in obj.to_primitives(MM):
            vals = tuple(sorted((k, rounded(v)) for k, v in vars(p).items()))
            counts[type(p).__name__, vals] += 1
    return list(fn), counts, found


def inspect_folder(name, folder):
    layout, footprints, assembly = board_plan(name)
    dx, dy = layout['copies'][0]['offset_mm']
    parts = Counter()
    result = {}
    with zipfile.ZipFile(folder / (name + '-single.zip')) as single, zipfile.ZipFile(folder / (name + '-panel.zip')) as pan:
        for layer in panel.layers(layout):
            suffix = '-' + layer.replace('.', '_').replace('SilkS', 'Silkscreen') + '.'
            srcname, = [f for f in single.namelist() if suffix in f]
            panelname, = [f for f in pan.namelist() if suffix in f]
            fn, old, _ = primitives(single.read(srcname), [0, 0], set())
            fid = layout['fiducials']
            expected_fids = set()
            if layer[0] in fid['sides'] and layer[1:] in ('.Cu', '.Mask'):
                diameter = fid['diameter_mm'] if layer.endswith('Cu') else fid['mask_opening_mm']
                expected_fids = {(x, y, diameter) for x, y in fid['centres_mm']}
            panel_fn, new, found = primitives(pan.read(panelname), [dx, dy], expected_fids)
            if fn != panel_fn or sorted(expected_fids) != sorted(found):
                raise ValueError(f'{name} {layer}: file function or fiducials differ')
            if layer != 'Edge.Cuts' and (old - new or sum((new - old).values()) != len(expected_fids)):
                raise ValueError(f'{name} {layer}: projected primitive mismatch: missing {sum((old-new).values())}, extra {sum((new-old).values())}')
            result[layer] = {'function': fn, 'single_primitives': sum(old.values()), 'panel_primitives': sum(new.values())}
        # Compare actual Excellon output paths including PTH vs NPTH and slot endpoints.
        holes = {}
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for kind, z in [('single', single), ('panel', pan)]:
                holes[kind] = Counter()
                for f in z.namelist():
                    if f.endswith('.drl'):
                        path = Path(tmp) / Path(f).name
                        path.write_bytes(z.read(f))
                        holes[kind].update(panel.drill_holes(path))
        moved = Counter()
        for (pl, d, *xy), count in holes['single'].items():
            moved[(pl, d, *(round(v + (dx if i % 2 == 0 else -dy), 4) for i, v in enumerate(xy)))] += count
        for key in ('mouse_bites', 'tooling_holes'):
            spec = layout[key]
            moved.update((False, spec['diameter_mm'], round(x, 4), round(-y, 4)) for x, y in spec['centres_mm'])
        if moved != holes['panel']:
            raise ValueError(f'{name}: drill readback differs')
    for kind, shift in [('single', [0, 0]), ('panel', [dx, dy])]:
        stem = name + '-' + kind
        with (folder / (stem + '-CPL.csv')).open() as stream:
            rows = list(csv.DictReader(stream))
        placement = {r['Designator']: r for r in rows}
        with (folder / (stem + '-BOM.csv')).open() as stream:
            bom = [(ref, r['JLCPCB Part #']) for r in csv.DictReader(stream) for ref in r['Designator'].split(',')]
        if (len(placement) != len(rows) or len(set(r for r, _ in bom)) != len(bom)
                or dict(bom) != {ref: line['lcsc'] for ref, line in assembly.items()} or set(placement) != set(assembly)):
            raise ValueError(f'{stem}: quantities, selection or supplier codes disagree')
        for ref, row in placement.items():
            f = footprints[ref]
            if (abs(float(row['Mid X']) - f['x'] - shift[0]) > 1e-4
                    or abs(float(row['Mid Y']) + f['y'] + shift[1]) > 1e-4
                    or abs(float(row['Rotation']) - f['rot'] % 360) > 1e-4
                    or row['Layer'] != ('Top' if f['layer'] == 'F.Cu' else 'Bottom')):
                raise ValueError(f'{stem} {ref}: placement differs')
        if kind == 'panel':
            parts.update(code for _, code in bom for _copy in range(2))
    return {'layers': result, 'holes_per_panel': sum(moved.values()), 'slots_per_panel': sum(v for h, v in moved.items() if len(h) == 6),
            'factory_placements_per_board': len(assembly), 'hand_refs': sorted(HAND[name]), 'land_refs': sorted(LANDS[name])}, parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    folder = args.folder
    quantities = json.loads((folder / 'quantities.json').read_text())
    identities = json.loads((folder / 'identities.json').read_text())
    report, counts = {}, Counter()
    for name in BOARDS:
        for ext, digest in identities['boards'][name].items():
            if jlc.sha(ROOT / R5D / name / (name + '.' + ext)) != digest:
                raise ValueError(f'{name}: stale identity')
        report[name], parts = inspect_folder(name, folder / name)
        counts.update(parts)
    if counts != quantities['factory_placed'] or quantities['boards'] != {**dict.fromkeys(BOARDS, 2), 'power_adapter': 0}:
        raise ValueError('purchase/placement counts disagree')
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
