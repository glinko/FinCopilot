#!/usr/bin/env python3
"""Install the pinned development tools in the designated operator's home."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import tarfile
import urllib.request
import venv

ROOT = Path(__file__).resolve().parents[1]


def run(args, env):
    return subprocess.check_output(args, env=env, text=True, stderr=subprocess.PIPE).strip()


def download(spec, path):
    algorithm = 'sha256' if 'sha256' in spec else 'sha512'
    expected = bytes.fromhex(spec['sha256']) if algorithm == 'sha256' else base64.b64decode(spec['integrity'].split('-', 1)[1])
    if not path.exists():
        with urllib.request.urlopen(spec['url'], timeout=30) as response, path.open('xb') as stream:
            while data := response.read(1024**2):
                stream.write(data)
    with path.open('rb') as stream:
        actual = hashlib.file_digest(stream, algorithm).digest()
    if actual != expected:
        raise RuntimeError('Tool archive checksum mismatch; no installation performed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-hostname', required=True)
    args = parser.parse_args()
    if platform.system() != 'Linux' or platform.machine() != 'x86_64' or os.geteuid() == 0:
        raise RuntimeError('Use the unprivileged development operator on Linux x86_64')
    if socket.gethostname() != args.expected_hostname:
        raise RuntimeError('Unexpected development host')
    pins = json.loads((ROOT/'toolchain.json').read_text())
    base = Path.home()/'.local/share/fincopilot/toolchain'
    cache = base/'downloads'
    cache.mkdir(parents=True, exist_ok=True)
    node_archive = cache/Path(pins['node']['url']).name
    uv_archive = cache/Path(pins['uv']['url']).name
    pnpm_archive = cache/Path(pins['pnpm']['url']).name
    for name, archive in (('node', node_archive), ('uv', uv_archive), ('pnpm', pnpm_archive)):
        download(pins[name], archive)
    node = base/('node-v'+pins['node']['version']+'-linux-x64')
    if not node.exists():
        with tarfile.open(node_archive) as archive:
            archive.extractall(base, filter='data')
    env = {**os.environ, 'PATH': str(node/'bin')+os.pathsep+os.environ['PATH']}
    if run([str(node/'bin/node'), '--version'], env) != 'v'+pins['node']['version']:
        raise RuntimeError('Unexpected Node version')
    uv = base/('uv-'+pins['uv']['version'])
    if not uv.exists():
        venv.EnvBuilder(with_pip=True).create(uv)
    run([str(uv/'bin/python'), '-m', 'pip', 'install', '--no-index', '--no-deps', str(uv_archive)], env)
    pnpm = base/('pnpm-'+pins['pnpm']['version'])
    if not (pnpm/'node_modules/.bin/pnpm').exists():
        run([str(node/'bin/npm'), 'install', '--prefix', str(pnpm), '--no-audit', '--no-fund', '--ignore-scripts', str(pnpm_archive)], env)
    bindir = Path.home()/'.local/bin'
    bindir.mkdir(parents=True, exist_ok=True)
    targets = {'node': node/'bin/node', 'npm': node/'bin/npm', 'npx': node/'bin/npx',
               'pnpm': pnpm/'node_modules/.bin/pnpm', 'uv': uv/'bin/uv', 'uvx': uv/'bin/uvx'}
    for name, target in targets.items():
        link = bindir/name
        if name == 'pnpm' and link.is_symlink() and not link.exists() and link.readlink() == pnpm/'bin/pnpm':
            link.unlink()  # Repair only the broken managed link from the initial bootstrap attempt.
        if link.exists() or link.is_symlink():
            if link.resolve() != target.resolve():
                raise RuntimeError('Existing operator tool path differs: '+name)
        else:
            link.symlink_to(target)
    env['PATH'] = str(bindir)+os.pathsep+env['PATH']
    versions = {name: run([str(bindir/name), '--version'], env) for name in ('node', 'pnpm', 'uv')}
    if versions['pnpm'] != pins['pnpm']['version'] or not versions['uv'].startswith('uv '+pins['uv']['version']+' '):
        raise RuntimeError('Installed tool version differs from pins')
    (base/'installed.json').write_text(json.dumps(versions, indent=2))
    print(json.dumps({'status': 'tools_installed', 'versions': versions, 'scope': 'operator_home'}))


if __name__ == '__main__':
    main()
