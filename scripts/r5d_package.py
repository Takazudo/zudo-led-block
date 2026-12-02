#!/usr/bin/env python3
"""Build an R5D review set in an empty directory, using the pinned KiCad 10.0.8 image.

The output contains three single-board references and three separate 1-up PCBA panels.
Run from a checkout at /repo in the pinned image, with an external writable output.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import a7_jlc_package as jlc
import a7_panel as panel

ROOT = jlc.ROOT
BOARDS = ('left', 'right', 'controller')
R5D = Path('engineering/a7/electronics/r5d')
HAND = {'left': {'J3'}, 'right': set(), 'controller': {'J5'}}
LANDS = {'left': {'TP1', 'TP2', 'TP3'}, 'right': set(),
         'controller': {'TP1', 'TP2', 'TP3', 'TP4', 'TP5'}}
BOM_HEADER = ['Comment', 'Designator', 'Footprint', 'JLCPCB Part #']
CPL_HEADER = ['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer']


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def board_plan(name):
    pcb = R5D / name / (name + '.kicad_pcb')
    facts = jlc.board_facts(pcb)
    if facts['thickness_mm'] != 0.8 or len(facts['copper_layers']) != (4 if name == 'controller' else 2):
        raise ValueError(f'{name}: unexpected thickness/layers')
    old_name = 'controller' if name == 'controller' else 'led_leaf'
    rows = json.loads((ROOT / jlc.LEDGER).read_text())['population']
    assembly = {r['ref']: r for r in rows if r['board'] == old_name and r['population'] == 'FITTED' and r['ref'] not in HAND[name]}
    footprints = {f['ref']: f for f in facts['footprints']}
    mechanical = {r for r, f in footprints.items() if name == 'left' and r == 'H1'
                  and f['footprint'] == 'R5D:GuideKey_NPTH_1.4'
                  and {'exclude_from_bom', 'exclude_from_pos_files'} <= set(f['flags'])}
    if set(assembly) | HAND[name] | LANDS[name] | mechanical != set(footprints):
        raise ValueError(f'{name}: incomplete population classification')
    for ref, line in assembly.items():
        f = footprints[ref]
        if line['footprint'] != f['footprint'] or (f['lcsc'] and f['lcsc'] != line['lcsc']) or f['dnp']:
            raise ValueError(f'{name} {ref}: source disagrees with assembly ledger')
    if name == 'controller' and footprints['J5']['layer'] != 'B.Cu':
        raise ValueError('J5 must be hand-installed on the back')
    b = dict(board=name, pcb=str(pcb), pcb_sha256=facts['sha256'], outline_mm=facts['outline_mm'],
             thickness_mm=0.8, pcba_tier={'tier': 'STANDARD'}, pcba_quantity=2,
             overhangs=jlc.overhangs(facts, footprints), assembly_sides=sorted({
                 'Top' if footprints[r]['layer'] == 'F.Cu' else 'Bottom' for r in assembly}))
    b['repo_panel'] = jlc.repo_panel(b, minimum_pcs=2)
    facts['edges'] = panel.edges_of(jlc, pcb)
    # The left extension changes the bounding rectangle. Place a tab only where the
    # physical Edge.Cuts covers its entire width, with no tab on a guide notch.
    blocked = {}
    xr, yr = facts['outline_mm']['x'], facts['outline_mm']['y']
    for side, axis, coord in [('left', 0, xr[0]), ('right', 0, xr[1]),
                              ('top', 1, yr[0]), ('bottom', 1, yr[1])]:
        start, end = yr if axis == 0 else xr
        spans = sorted((min(a[1-axis], z[1-axis]), max(a[1-axis], z[1-axis]))
                       for kind, a, z in facts['edges'] if kind == 'gr_line' and a[axis] == z[axis] == coord)
        cursor = start
        blocked[side] = []
        for lo, hi in spans:
            if lo > cursor:
                blocked[side].append((cursor-start, lo-start))
            cursor = max(cursor, hi)
        if cursor < end:
            blocked[side].append((cursor-start, end-start))
    facts['edge_keepouts'] = blocked
    lay = panel.layout(b, facts, footprints)
    lay['stable_feature_ids'] = True
    if lay['drc_waivers'] or lay['tabs_per_copy']['1'] < 2:
        raise ValueError(f'{name}: panel retention needs review')
    return lay, footprints, assembly


def population_csv(footprints, assembly, offset):
    dx, dy = offset
    placements, groups = [], defaultdict(list)
    for ref in sorted(assembly, key=panel.ref_key):
        f, r = footprints[ref], assembly[ref]
        placements.append(dict(zip(CPL_HEADER, [ref, panel.fmt(f['x'] + dx), panel.fmt(-f['y'] - dy),
                                               panel.fmt(jlc.norm_rot(f['rot'])), 'Top' if f['layer'] == 'F.Cu' else 'Bottom'])))
        groups[r['mpn'], f['footprint'].split(':')[-1], r['lcsc']].append(ref)
    components = [dict(zip(BOM_HEADER, [mpn, ','.join(refs), footprint, code]))
                  for (mpn, footprint, code), refs in groups.items()]
    return jlc.to_csv(BOM_HEADER, components), jlc.to_csv(CPL_HEADER, placements)


def run(*args):
    subprocess.run(list(map(str, args)), check=True, stdout=subprocess.DEVNULL)


def export(pcb, target):
    target.mkdir()
    name = pcb.stem
    layers = panel.layers({'board': 'controller' if name.startswith('controller') else 'leaf'})
    run('kicad-cli', 'pcb', 'export', 'gerbers', '--layers', ','.join(layers), '--output', str(target) + '/', pcb)
    run('kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm',
        '--excellon-separate-th', '--output', str(target) + '/', pcb)
    expected = {name + '-' + layer.replace('.', '_').replace('SilkS', 'Silkscreen') for layer in layers}
    observed = {p.stem for p in target.iterdir() if p.suffix not in ('.drl', '.gbrjob')}
    if expected != observed or not (target / (name + '-PTH.drl')).is_file():
        raise ValueError(f'{name}: missing/wrong plotted layers or plated drill')
    return layers


def archive(src, dest, stamp):
    """Freeze volatile creation metadata only. Preserve commands, attributes and ordering."""
    with zipfile.ZipFile(dest, 'w') as z:
        for f in sorted(src.iterdir()):
            data = f.read_bytes()
            if f.suffix == '.gbrjob':
                job = json.loads(data)
                job['Header']['CreationDate'] = stamp
                data = (json.dumps(job, indent=2) + '\n').encode()
            else:
                data = re.sub(rb'(?<=CreationDate,)[^*\r\n]+', stamp.encode(), data)
                data = re.sub(rb'(G04 Created by [^*\n]*? date )[^*\n]+', rb'\g<1>' + stamp.encode(), data)
                data = re.sub(rb'(; #@! TF.CreationDate,)[^\r\n]+', rb'\g<1>' + stamp.encode(), data)
                data = re.sub(rb'(; DRILL file [^\r\n]*? date )[^\r\n]+', rb'\g<1>' + stamp.encode(), data)
            info = zipfile.ZipInfo(f.name)
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)


def filtered_positions(pcb, name, folder):
    pos = folder / 'positions.csv'
    run('kicad-cli', 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '--output', pos, pcb)
    with pos.open() as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    hand = HAND[name]
    found = {r['Ref'] for r in rows}
    if not hand <= found or (name == 'controller' and next(r for r in rows if r['Ref'] == 'J5')['Side'] != 'bottom'):
        raise ValueError(f'{name}: hand connector missing or on wrong face in native placement')
    with pos.open('w') as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(r for r in rows if r['Ref'] not in hand)
    return pos


def panel_drawing(lay, dest):
    w, h = lay['panel_mm']
    def rect(r, color):
        x, y, x2, y2 = r
        return f'<rect x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" fill="{color}"/>'
    items = [rect([0, 0, w, h], '#a9b9a5')]
    dx, dy = lay['copies'][0]['offset_mm']
    items.append(rect(lay['copies'][0]['slot_mm'], '#fff'))
    for _, a, b in panel.edges_of(jlc, lay['pcb']):
        items.append(f'<path d="M{dx+a[0]} {dy+a[1]}L{dx+b[0]} {dy+b[1]}" stroke="#222" stroke-width=".22"/>')
    items.extend(rect(t['rect_mm'], '#91844a') for t in lay['tabs'])
    for key in ('tooling_holes', 'mouse_bites', 'fiducials'):
        d = lay[key]
        for x, y in d['centres_mm']:
            items.append(f'<circle cx="{x}" cy="{y}" r="{d["diameter_mm"]/2}" fill="#222"/>')
    dest.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><title>{lay["board"]} front, 1-up</title>' + ''.join(items) + '</svg>\n')


def build_board(name, output, work, stamp):
    lay, footprints, assembly = board_plan(name)
    spec = work / 'layout.json'
    write_json(spec, lay)
    src = ROOT / lay['pcb']
    single = work / 'src'
    panel_dir = work / 'panel'
    single.mkdir()
    panel_dir.mkdir()
    dst = panel_dir / (name + '-panel.kicad_pcb')
    for ext in ('.kicad_pro', '.kicad_dru'):
        if src.with_suffix(ext).is_file():
            shutil.copyfile(src.with_suffix(ext), dst.with_suffix(ext))
    table = (src.parent / 'fp-lib-table').read_text()
    (panel_dir / 'fp-lib-table').write_text(table.replace('${KIPRJMOD}', str(src.parent)))
    run(sys.executable, work.parent / 'build-panel.py', spec, dst)
    for kind, pcb, data, offset in [('single', src, single, [0, 0]), ('panel', dst, panel_dir, lay['copies'][0]['offset_mm'])]:
        stem = f'{name}-{kind}'
        bom, cpl = population_csv(footprints, assembly, offset)
        (output / (stem + '-BOM.csv')).write_text(bom)
        (output / (stem + '-CPL.csv')).write_text(cpl)
        pos = filtered_positions(pcb, name, data)
        diff = jlc.compare_pos(pos, output / (stem + '-CPL.csv'))
        if diff:
            raise ValueError(diff)
        if kind == 'panel':
            shutil.copyfile(pos, work / 'panel-pos.csv')
        run(sys.executable, work.parent / 'panel-items.py', pcb, spec if kind == 'panel' else '-', work / ('panel-items.json' if kind == 'panel' else 'src-items.json'))
        run('kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-error', '--severity-warning', '--output', work / ('panel-drc.json' if kind == 'panel' else 'src-drc.json'), pcb)
        export(pcb, data / 'gerbers')
        (data / 'drill').mkdir()
        for f in (data / 'gerbers').glob('*.drl'):
            shutil.copyfile(f, data / 'drill' / f.name)
        archive(data / 'gerbers', output / (stem + '.zip'), stamp)
    summary = panel.verify(lay, work, {f'{name}-panel_CPL_DRYRUN.csv': cpl})
    if summary['failures'] or summary['drc']['source'] or summary['drc']['panel']:
        raise ValueError(f'{name}: {summary}')
    write_json(output / 'verification.json', summary)
    write_json(output / 'layout.json', lay)
    panel_drawing(lay, output / 'panel.svg')
    return {ref: assembly[ref]['lcsc'] for ref in assembly}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--source-manifest', type=Path, required=True,
                        help='git-proven inputs produced by r5d_package_verify.py manifest')
    parser.add_argument('--date', required=True, help='YYYY-MM-DD for reproducible creation metadata')
    args = parser.parse_args()
    inputs = json.loads(args.source_manifest.read_text())
    if not re.fullmatch('[a-f0-9]{40}', inputs['source_commit']) or not re.fullmatch(r'\d{4}-\d\d-\d\d', args.date):
        parser.error('expected full source SHA and ISO date')
    if subprocess.check_output(['kicad-cli', 'version'], text=True).strip() != '10.0.8':
        parser.error('pinned KiCad 10.0.8 required')
    if args.out.exists() and any(args.out.iterdir()):
        parser.error('--out must be empty')
    args.out.mkdir(parents=True, exist_ok=True)
    ids, counts = {}, Counter()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / 'build-panel.py').write_text(panel.BUILD_PY.replace("'/repo/'", repr(str(ROOT) + '/')))
        (base / 'panel-items.py').write_text(panel.ITEMS_PY.replace("'/repo/'", repr(str(ROOT) + '/')))
        for n in BOARDS:
            (args.out / n).mkdir()
            (base / n).mkdir()
            ids[n] = {e: jlc.sha(ROOT / R5D / n / f'{n}.{e}') for e in ('kicad_pcb', 'kicad_sch')}
            if ids[n] != inputs['boards'][n]:
                raise ValueError(f'{n}: working input differs from source commit manifest')
            items = build_board(n, args.out / n, base / n, args.date + 'T00:00:00+00:00')
            counts.update(list(items.values()) * 2)
    write_json(args.out / 'identities.json', dict(revision='A7-3HP-R5D', source_commit=inputs['source_commit'],
               image=json.loads((ROOT / panel.PROFILE).read_text())['image'], boards=ids))
    write_json(args.out / 'quantities.json', dict(boards={**dict.fromkeys(BOARDS, 2), 'power_adapter': 0}, factory_placed=counts))
    for name in ('README.md', 'harness.svg'):
        shutil.copyfile(ROOT / 'engineering/a7/jlc-package/r5d-instructions' / name, args.out / name)


def add_readback(folder):
    # Run outside the KiCad image with the pinned optical requirements installed.
    output = subprocess.check_output([sys.executable, str(ROOT / 'scripts/r5d_package_readback.py'), str(folder)])
    (folder / 'readback.json').write_bytes(output)
    files = sorted(p for p in folder.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
    (folder / 'SHA256SUMS').write_text(''.join(f'{jlc.sha(f)}  {f.relative_to(folder)}\n' for f in files))


if __name__ == '__main__':
    main()
