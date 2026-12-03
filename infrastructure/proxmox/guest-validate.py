#!/usr/bin/env python3
"""Validate the new guest with a disposable Compose project across a reboot."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path('/var/lib/fincopilot-bootstrap')
PROJECT = 'fincopilot-bootstrap-check'
FILE = ROOT/'check.compose.json'
STATE = ROOT/'check-state.json'


def run(args, timeout=30):
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if proc.returncode:
        raise RuntimeError(f'{args[0]} exited {proc.returncode}; output suppressed')
    return proc.stdout.strip()


def compose(*args):
    return run(['docker', 'compose', '--project-name', PROJECT, '-f', str(FILE), *args])


def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify'])
    parser.add_argument('--expected-hostname', required=True)
    parser.add_argument('--management-cidr')
    args = parser.parse_args()
    if os.geteuid() != 0 or socket.gethostname() != args.expected_hostname:
        raise RuntimeError('Expected root in the designated new guest')
    if run(['systemd-detect-virt']) not in {'kvm', 'qemu'}:
        raise RuntimeError('Expected a virtual machine')
    if json.loads((ROOT/'runtime-status.json').read_text())['status'] != 'ready_for_validation':
        raise RuntimeError('Runtime installation is incomplete')
    if args.action == 'prepare':
        network = ipaddress.ip_network(args.management_cidr, strict=True)
        if network.version != 4 or not network.is_private or network.prefixlen < 24:
            raise RuntimeError('Expected the scoped private management subnet')
        if STATE.exists() or FILE.exists():
            raise RuntimeError('Existing validation project; inspect before rerunning prepare')
        ci = subprocess.run(['cloud-init', 'status', '--format', 'json'], capture_output=True, text=True)
        cloud = json.loads(ci.stdout)
        if cloud['status'] != 'done' or cloud.get('errors'):
            raise RuntimeError('cloud-init is not done or has fatal errors')
        policy = Path('/etc/ssh/sshd_config.d/00-fincopilot.conf')
        policy.write_text('PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n')
        run(['/usr/sbin/sshd', '-t'])
        run(['systemctl', 'reload', 'ssh'])
        run(['ufw', 'default', 'deny', 'incoming'])
        run(['ufw', 'default', 'allow', 'outgoing'])
        run(['ufw', 'allow', 'from', str(network), 'to', 'any', 'port', '22', 'proto', 'tcp'])
        run(['ufw', '--force', 'enable'])
        run(['install', '-d', '-o', 'fincopilot', '-g', 'fincopilot', '-m', '0750', '/srv/fincopilot'])
        run(['install', '-d', '-m', '0700', '/etc/fincopilot', '/var/lib/fincopilot'])
        journal = Path('/etc/systemd/journald.conf.d/50-fincopilot.conf')
        journal.parent.mkdir(parents=True, exist_ok=True)
        journal.write_text('[Journal]\nSystemMaxUse=100M\nRuntimeMaxUse=50M\nSystemMaxFileSize=25M\n')
        run(['systemctl', 'restart', 'systemd-journald'])
        existing = run(['docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT])
        if existing:
            raise RuntimeError('An existing project uses the validation name')
        run(['docker', 'pull', 'busybox:stable'], timeout=90)
        image = run(['docker', 'image', 'inspect', '--format', '{{index .RepoDigests 0}}', 'busybox:stable'])
        if not re.fullmatch(r'[A-Za-z0-9./_-]+@sha256:[a-f0-9]{64}', image):
            raise RuntimeError('An immutable official smoke-image digest is required')
        config = {'services': {'probe': {'image': image, 'network_mode': 'none', 'read_only': True,
                  'cap_drop': ['ALL'], 'security_opt': ['no-new-privileges:true'],
                  'mem_limit': '32m', 'cpus': 0.25, 'pids_limit': 32, 'restart': 'unless-stopped',
                  'command': ['sleep', '3600'],
                  'volumes': ['probe-data:/check']}}, 'volumes': {'probe-data': {}}}
        FILE.write_text(json.dumps(config, indent=2)); FILE.chmod(0o600)
        compose('config', '--quiet')
        compose('up', '--detach', '--pull', 'never')
        compose('exec', '-T', 'probe', 'sh', '-c', 'printf fincopilot-bootstrap-synthetic > /check/marker')
        marker = compose('exec', '-T', 'probe', 'cat', '/check/marker')
        if marker != 'fincopilot-bootstrap-synthetic':
            raise RuntimeError('Synthetic volume marker is missing')
        container = compose('ps', '-q', 'probe')
        state = {'phase': 'prepared_for_reboot', 'boot_id_before': boot_id(), 'container_id': container,
                 'image_digest': image, 'compose_project': PROJECT, 'cloud_init_exit': ci.returncode,
                 'cloud_init_recoverable': cloud.get('recoverable_errors', {})}
        STATE.write_text(json.dumps(state, indent=2)); STATE.chmod(0o600)
        print(json.dumps(state))
        return
    state = json.loads(STATE.read_text())
    if state['compose_project'] != PROJECT or state['phase'] != 'prepared_for_reboot':
        raise RuntimeError('Unexpected validation state')
    if boot_id() == state['boot_id_before']:
        raise RuntimeError('Guest has not rebooted')
    container = compose('ps', '-aq', 'probe')
    if container != state['container_id']:
        raise RuntimeError('Validation container identity changed')
    for _ in range(10):
        if run(['docker', 'inspect', '--format', '{{.State.Running}}', container]) == 'true':
            break
        time.sleep(1)
    marker = compose('exec', '-T', 'probe', 'cat', '/check/marker')
    if marker != 'fincopilot-bootstrap-synthetic':
        raise RuntimeError('Volume did not preserve its synthetic marker')
    volume = PROJECT+'_probe-data'
    label = run(['docker', 'volume', 'inspect', '--format', '{{index .Labels "com.docker.compose.project"}}', volume])
    if label != PROJECT:
        raise RuntimeError('Refusing to remove an unowned volume')
    compose('down', '--volumes')  # Only this explicitly disposable synthetic project.
    if run(['docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT]):
        raise RuntimeError('Disposable project cleanup incomplete')
    state.update(phase='verified_and_cleaned', boot_id_after=boot_id(), persistence_passed=True,
                 container_autostart_passed=True, cleanup_passed=True)
    STATE.write_text(json.dumps(state, indent=2))
    runtime = json.loads((ROOT/'runtime-status.json').read_text())
    runtime.update(status='baseline_ready_for_review', validated_utc=datetime.now(timezone.utc).isoformat())
    (ROOT/'runtime-status.json').write_text(json.dumps(runtime, indent=2))
    print(json.dumps(state))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'status': 'error', 'type': type(exc).__name__,
                          'detail': str(exc) if isinstance(exc, RuntimeError) else 'Private details suppressed'}), file=sys.stderr)
        raise SystemExit(1)
