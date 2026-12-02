#!/usr/bin/env python3
"""Verify R5D set membership, source commit and all sums, or regenerate for byte comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import r5d_package as fab

SET = fab.ROOT / 'engineering/a7/jlc-package/review/2026-12-02'


def source_manifest(commit):
    if len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit):
        raise ValueError('full source commit required')
    ids = {}
    for n in fab.BOARDS:
        ids[n] = {}
        for ext in ('kicad_sch', 'kicad_pcb'):
            path = fab.R5D / n / f'{n}.{ext}'
            data = subprocess.check_output(['git', '-C', str(fab.ROOT), 'show', f'{commit}:{path.as_posix()}'])
            if data != (fab.ROOT / path).read_bytes():
                raise ValueError(f'{path} differs from source commit {commit}')
            ids[n][ext] = hashlib.sha256(data).hexdigest()
    return {'source_commit': commit, 'boards': ids}


def verify_files(folder):
    expected = {'identities.json', 'quantities.json', 'readback.json', 'README.md', 'harness.svg'}
    for n in fab.BOARDS:
        expected.update(f'{n}/{n}-{kind}{suffix}' for kind in ('single', 'panel') for suffix in ('.zip', '-BOM.csv', '-CPL.csv'))
        expected.update(f'{n}/{f}' for f in ('layout.json', 'verification.json', 'panel.svg'))
    hashes = {}
    for line in (folder / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        if name in hashes:
            raise ValueError(f'duplicate digest for {name}')
        hashes[name] = digest
    if folder.is_symlink() or any(p.is_symlink() for p in folder.rglob('*')):
        raise ValueError('review set contains a symlink')
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    if set(hashes) != expected or actual != expected | {'SHA256SUMS'}:
        raise ValueError(f'wrong membership: missing {expected - actual}, extra {actual - expected - {"SHA256SUMS"}}')
    for name, digest in hashes.items():
        if fab.jlc.sha(folder / name) != digest:
            raise ValueError(f'{folder/name}: differs from recorded sum')
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['manifest', 'verify', 'regenerate'])
    parser.add_argument('--commit')
    parser.add_argument('--set', dest='folder', type=Path, default=SET)
    args = parser.parse_args()
    if args.command == 'manifest':
        if not args.commit:
            parser.error('manifest needs --commit')
        print(json.dumps(source_manifest(args.commit), indent=2))
        return
    sums = verify_files(args.folder)
    identities = json.loads((args.folder / 'identities.json').read_text())
    inputs = source_manifest(identities['source_commit'])
    if inputs['boards'] != identities['boards']:
        raise ValueError('archived identities disagree with the source commit')
    if args.command == 'regenerate':
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'inputs.json').write_text(json.dumps(inputs))
            image = json.loads((fab.ROOT / fab.panel.PROFILE).read_text())['image']
            subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--cap-drop', 'ALL',
                            '--security-opt', 'no-new-privileges', '--cpus', '2', '--memory', '3g',
                            '--user', f'{os.getuid()}:{os.getgid()}', '-e', 'HOME=/tmp', '-e', 'PYTHONDONTWRITEBYTECODE=1',
                            '-v', f'{fab.ROOT}:/repo:ro', '-v', f'{path}:/out', '-w', '/repo', image,
                            'python3', 'scripts/r5d_package.py', '--out', '/out/set', '--source-manifest',
                            '/out/inputs.json', '--date', args.folder.name], check=True)
            generated = path / 'set'
            fab.add_readback(generated)
            for name in [*sums, 'SHA256SUMS']:
                if (generated / name).read_bytes() != (args.folder / name).read_bytes():
                    raise ValueError(f'{name}: fresh output differs')
    print(f'PASS {args.command}: {len(sums)} files, {inputs["source_commit"]}')


if __name__ == '__main__':
    main()
