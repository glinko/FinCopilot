import importlib.util
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from http.cookiejar import Cookie
from urllib.request import Request
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2]/'scripts/dev-stack.py'
SPEC = importlib.util.spec_from_file_location('dev_stack', SCRIPT)
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)


def synthetic_values():
    return {'APP_ENV': 'development', 'DATA_MODE': 'synthetic',
            'FINCOPILOT_HOSTNAME': socket.gethostname(), 'FINCOPILOT_INSTANCE_ID': 'a'*32,
            **{key: f'{index:064x}' for index, key in enumerate(STACK.PASSWORDS, 1)}}


@unittest.skipUnless(sys.platform == 'linux', 'Linux permissions and operator command boundary')
class StackSafetyTests(unittest.TestCase):
    def test_identity_extension_preserves_existing_secrets_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            legacy = {k: v for k, v in synthetic_values().items() if k not in STACK.IDENTITY_SECRETS}
            path = root/'.env'
            path.write_text(''.join(k+'='+v+'\n' for k, v in legacy.items()))
            path.chmod(0o600)
            reader = STACK.read_env
            guard = 'development|synthetic|'+STACK.PROJECT+'|'+legacy['FINCOPILOT_INSTANCE_ID']
            with patch.object(STACK, 'ROOT', root), patch.object(STACK, 'read_env', side_effect=lambda: reader(root)), patch.object(STACK, 'check_ownership'), patch.object(STACK, 'docker', side_effect=['owned-postgres', guard]):
                STACK.configure_identity()
            current = reader(root)
            self.assertEqual({k: current[k] for k in legacy}, legacy)
            self.assertEqual(set(current), STACK.KEYS)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(len(set(current[k] for k in STACK.PASSWORDS)), len(STACK.PASSWORDS))
            before = path.read_bytes()
            with patch.object(STACK, 'ROOT', root), patch.object(STACK, 'read_env', return_value=current), patch.object(STACK, 'docker') as docker:
                STACK.configure_identity()
                docker.assert_not_called()
            self.assertEqual(path.read_bytes(), before)

    def test_identity_extension_rejects_wrong_instance_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            legacy = {k: v for k, v in synthetic_values().items() if k not in STACK.IDENTITY_SECRETS}
            path = root/'.env'
            path.write_text(''.join(k+'='+v+'\n' for k, v in legacy.items()))
            path.chmod(0o600)
            before = path.read_bytes()
            with patch.object(STACK, 'ROOT', root), patch.object(STACK, 'read_env', return_value=legacy), patch.object(STACK, 'check_ownership'), patch.object(STACK, 'docker', side_effect=['owned-postgres', 'foreign']):
                with self.assertRaisesRegex(STACK.StackError, 'guard mismatch'):
                    STACK.configure_identity()
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(root.iterdir()), [path])

    def test_non_demo_refused_before_docker(self):
        for key, value in [('APP_ENV', 'production'), ('APP_ENV', 'staging'), ('DATA_MODE', 'live')]:
            values = synthetic_values()
            values[key] = value
            with self.subTest(key=key, value=value), patch.object(STACK, 'load_env', side_effect=lambda: STACK.validate_values(values)), patch.object(STACK, 'docker') as docker:
                with self.assertRaises(STACK.StackError):
                    STACK.execute('reset-demo')
                docker.assert_not_called()

    def test_actual_negative_cli_never_invokes_sudo(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'scripts').mkdir()
            shutil.copyfile(SCRIPT, root/'scripts/dev-stack.py')
            values = synthetic_values()
            values['APP_ENV'] = 'production'
            (root/'.env').write_text(''.join(f'{key}={value}\n' for key, value in values.items()))
            (root/'.env').chmod(0o600)
            canary = root/'docker-was-invoked'
            (root/'sudo').write_text('#!/bin/sh\ntouch "'+str(canary)+'"\nexit 99\n')
            (root/'sudo').chmod(0o700)
            result = subprocess.run([sys.executable, str(root/'scripts/dev-stack.py'), 'reset-demo'],
                                    capture_output=True, text=True, env={**os.environ, 'PATH': str(root)+':'+os.environ['PATH']})
            self.assertEqual(result.returncode, 2)
            self.assertIn('only APP_ENV=development', result.stderr)
            self.assertFalse(canary.exists())

    def test_private_env_permissions_and_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'.env'
            path.write_text(''.join(f'{key}={value}\n' for key, value in synthetic_values().items()))
            path.chmod(0o600)
            self.assertEqual(STACK.load_env(root)['DATA_MODE'], 'synthetic')
            path.chmod(0o644)
            with self.assertRaises(STACK.StackError):
                STACK.load_env(root)
            path.rename(root/'saved')
            path.symlink_to(root/'saved')
            with self.assertRaises(STACK.StackError):
                STACK.load_env(root)

    def test_invalid_or_duplicate_credentials(self):
        for change in ({'REDIS_PASSWORD': 'change_me'}, {'EXTRA': 'ignored?'}):
            with self.subTest(change=change), self.assertRaises(STACK.StackError):
                STACK.validate_values({**synthetic_values(), **change})
        values = synthetic_values()
        values['REDIS_PASSWORD'] = values['RABBITMQ_PASSWORD']
        with self.assertRaises(STACK.StackError):
            STACK.validate_values(values)

    def test_foreign_named_volume_refused(self):
        values = synthetic_values()
        with patch.object(STACK, 'docker', side_effect=[next(iter(STACK.VOLUMES)), '[{"Labels":{"com.docker.compose.project":"other"}}]']):
            with self.assertRaisesRegex(STACK.StackError, 'volume ownership'):
                STACK.check_ownership(values)

    def test_wrong_database_guard_refused(self):
        with patch.object(STACK, 'sql', return_value='development|synthetic|fincopilot-dev|'+'b'*32):
            with self.assertRaisesRegex(STACK.StackError, 'guard mismatch'):
                STACK.verify_database_target(synthetic_values())

    def test_foreign_network_refused(self):
        values = synthetic_values()
        with patch.object(STACK, 'docker', side_effect=['', STACK.PROJECT+'_private', '[{"Internal":false,"Labels":{}}]']):
            with self.assertRaisesRegex(STACK.StackError, 'network ownership'):
                STACK.check_ownership(values)

    def test_lost_environment_never_replaces_volume_secrets(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(STACK, 'ROOT', Path(directory)), patch.object(STACK, 'docker', side_effect=[next(iter(STACK.VOLUMES)), '']):
            with self.assertRaisesRegex(STACK.StackError, 'existing stack without .env'):
                STACK.bootstrap(socket.gethostname())
            self.assertFalse((Path(directory)/'.env').exists())

    def test_command_environment_and_error_redaction(self):
        values = synthetic_values()
        process = subprocess.CompletedProcess([], 1, '', 'problem '+values['REDIS_PASSWORD'])
        with patch.dict(os.environ, {'DOCKER_HOST': 'tcp://wrong-target', 'APP_ENV': 'production'}), patch.object(STACK.subprocess, 'run', return_value=process) as run:
            with self.assertRaises(STACK.StackError) as raised:
                STACK.run(['unused'], values)
            self.assertNotIn(values['REDIS_PASSWORD'], str(raised.exception))
            self.assertIn('[REDACTED]', str(raised.exception))
            self.assertNotIn('DOCKER_HOST', run.call_args.kwargs['env'])
            self.assertNotIn('APP_ENV', run.call_args.kwargs['env'])

    def test_browser_cookie_exception_is_local_only(self):
        spec = importlib.util.spec_from_file_location('verify_infra', SCRIPT.with_name('verify-infra.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cookie = Cookie(0, 'synthetic', 'synthetic', None, False, 'localhost', False, False,
                        '/', True, True, None, True, None, None, {})
        policy = module.LocalhostBrowserCookies()
        self.assertTrue(policy.return_ok_secure(cookie, Request('http://localhost:18080/')))
        self.assertFalse(policy.return_ok_secure(cookie, Request('http://example.invalid:18080/')))
        self.assertFalse(policy.return_ok_secure(cookie, Request('http://localhost:18081/')))


if __name__ == '__main__':
    unittest.main()
