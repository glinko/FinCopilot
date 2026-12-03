#!/usr/bin/env python3
"""Repository hygiene checks; no task selection, acceptance or deployment."""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    'README.md', 'AGENTS.md', 'CONTRIBUTING.md', 'SECURITY.md', '.env.example',
    '.editorconfig', 'Makefile', 'package.json', 'pnpm-workspace.yaml', 'pnpm-lock.yaml',
    'pyproject.toml', 'uv.lock', '.python-version', '.node-version', 'toolchain.json',
    'docs/decisions/ADR_TEMPLATE.md', 'docs/decisions/ADR-001-project-foundation.md',
    'docs/phases/PHASE_00_RECONCILIATION.md',
    'docs/implementation/phase-00/reports/P0-01_REPORT.md',
    'apps/api/README.md', 'apps/web/README.md', 'packages/ui/README.md',
    'packages/api-client/README.md', 'packages/financial-domain/README.md',
    'workers/README.md', 'infrastructure/README.md', 'scripts/README.md', 'tests/README.md',
)
PATTERNS = {
    'private-key': re.compile(rb'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----'),
    'github-token': re.compile(rb'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b'),
    'hf-token': re.compile(rb'\bhf_[A-Za-z0-9]{25,}\b'),
    'synthetic-canary': re.compile(rb'FINCOPILOT_TEST_SECRET_[A-Z0-9]{24,}'),
}


def git_files(root):
    raw = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'])
    return sorted(set(x.decode('utf-8') for x in raw.split(b'\0') if x))


def broken_links(root, path, text):
    errors = []
    for target in re.findall(r'\]\(([^)\s]+)(?:\s+"[^"]*")?\)', text):
        parsed = urlsplit(target.strip('<>'))
        if parsed.scheme or not parsed.path:
            continue
        destination = (path.parent/unquote(parsed.path)).resolve()
        if not destination.is_relative_to(root.resolve()) or not destination.exists():
            errors.append(f'{path.relative_to(root)}: unresolved local link {target}')
    return errors


def scan_files(root, files, syntax=False):
    errors = []
    scanned = 0
    skipped = 0
    for name in files:
        path = root/name
        private_env = path.name == '.env' or (path.name.startswith('.env.') and path.name != '.env.example')
        if private_env or name.endswith('.private.json'):
            errors.append(name+': private artifact is included; content not read')
            continue
        if path.is_symlink():
            errors.append(name+': symlink not followed by repository scan')
            continue
        if not path.is_file():
            errors.append(name+': included file is missing')
            continue
        if path.stat().st_size > 1024**2:
            skipped += 1
            continue
        data = path.read_bytes()
        if b'\0' in data:
            skipped += 1
            continue
        scanned += 1
        for label, pattern in PATTERNS.items():
            match = pattern.search(data)
            if match:
                line = data[:match.start()].count(b'\n')+1
                errors.append(f'{name}:{line}: possible {label}; value suppressed')
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            skipped += 1
            continue
        if path.suffix == '.md':
            errors.extend(broken_links(root, path, text))
        if syntax and path.suffix == '.py':
            try:
                ast.parse(text, filename=name)
            except SyntaxError as exc:
                errors.append(f'{name}:{exc.lineno}: Python syntax error')
    return {'errors': errors, 'text_files_scanned': scanned, 'binary_or_large_files_skipped': skipped}


def consistency(root):
    pins = json.loads((root/'toolchain.json').read_text())
    js = json.loads((root/'package.json').read_text())
    py = tomllib.loads((root/'pyproject.toml').read_text())
    errors = []
    pairs = [
        (js.get('private'), True, 'root package must remain private'),
        (js.get('packageManager'), 'pnpm@'+pins['pnpm']['version'], 'pnpm pin differs'),
        ((root/'.node-version').read_text().strip(), pins['node']['version'], 'Node pin differs'),
        ((root/'.python-version').read_text().strip(), pins['python'], 'Python pin differs'),
        (py['tool']['uv'].get('required-version'), '=='+pins['uv']['version'], 'uv pin differs'),
    ]
    for actual, expected, message in pairs:
        if actual != expected:
            errors.append(message)
    for name, should_ignore in (('.env', True), ('.env.local', True), ('inventory.private.json', True), ('.env.example', False)):
        status = subprocess.run(['git', '-C', str(root), 'check-ignore', '--quiet', '--no-index', name], capture_output=True).returncode
        if status not in (0, 1) or (status == 0) != should_ignore:
            errors.append(name+': ignore rule mismatch')
    return errors


def doctor(root):
    pins = json.loads((root/'toolchain.json').read_text())
    results = {'python': {'status': 'Available' if sys.version_info[:2] == (3, 12) else 'Unavailable',
                          'version': '.'.join(map(str, sys.version_info[:3]))}}
    for name, expected in (('node', 'v'+pins['node']['version']), ('pnpm', pins['pnpm']['version']), ('uv', 'uv '+pins['uv']['version'])):
        try:
            proc = subprocess.run([name, '--version'], capture_output=True, text=True, timeout=10)
            version = proc.stdout.strip()
            valid = proc.returncode == 0 and (version == expected or (name == 'uv' and version.startswith(expected+' ')))
            results[name] = {'status': 'Available' if valid else 'Unavailable', 'version': version}
        except (OSError, subprocess.TimeoutExpired):
            results[name] = {'status': 'Unavailable', 'version': None}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--doctor', action='store_true')
    parser.add_argument('--syntax', action='store_true')
    args = parser.parse_args()
    if args.doctor:
        result = doctor(ROOT)
        print(json.dumps(result, indent=2))
        return 0 if all(x['status'] == 'Available' for x in result.values()) else 1
    missing = [name for name in REQUIRED if not (ROOT/name).is_file()]
    if missing:
        print(json.dumps({'status': 'failed', 'missing': missing}, indent=2))
        return 1
    result = scan_files(ROOT, git_files(ROOT), syntax=args.syntax)
    result['errors'].extend(consistency(ROOT))
    result['status'] = 'failed' if result['errors'] else 'passed'
    result['scope'] = 'repository hygiene; heuristic scan, not security certification'
    print(json.dumps(result, indent=2))
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
