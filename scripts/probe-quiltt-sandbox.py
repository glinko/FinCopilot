#!/usr/bin/env python3
"""Opt-in, read-only Quiltt Sandbox credential check; no product adapter."""
import argparse
import base64
import ctypes
import getpass
import json
import os
import secrets
import sys
import urllib.error
import urllib.request
import warnings
from ctypes import wintypes
from pathlib import Path

BASE = 'https://api.quiltt.io/v1/profiles/'
LOCAL = Path(__file__).resolve().parents[1] / 'artifacts' / 'quiltt-sandbox.private.json'
ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'


class ProbeFailure(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_secret(secret):
    if not isinstance(secret, str) or not 16 <= len(secret) <= 256 or any(
        ord(char) < 33 or ord(char) > 126 for char in secret
    ):
        raise ProbeFailure('Invalid credential format')
    return secret


def protect(data, *, encrypt):
    """Current Windows user DPAPI; no machine-wide or UI-assisted protection."""
    if os.name != 'nt':
        raise ProbeFailure('Local secret storage requires Windows DPAPI')

    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_char))]

    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    func = crypt.CryptProtectData if encrypt else crypt.CryptUnprotectData
    func.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    func.restype = wintypes.BOOL
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    target = Blob()
    if not func(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise ProbeFailure('DPAPI failed')
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        kernel.LocalFree(ctypes.cast(target.data, ctypes.c_void_p))


def save_secret(secret, path=LOCAL):
    encrypted = protect(validate_secret(secret).encode('ascii'), encrypt=True)
    payload = {'mode': 'SANDBOX', 'protection': 'Windows current-user DPAPI',
        'ciphertext': base64.b64encode(encrypted).decode('ascii')}
    path.parent.mkdir(parents=True, exist_ok=True)
    # Never overwrite an existing credential implicitly, even after failed input.
    with path.open('x', encoding='utf-8') as handle:
        json.dump(payload, handle)


def load_secret(path=LOCAL):
    if path.stat().st_size > 16384:
        raise ProbeFailure('Invalid local configuration')
    payload = json.loads(path.read_text(encoding='utf-8'))
    if payload.get('mode') != 'SANDBOX' or payload.get('protection') != 'Windows current-user DPAPI':
        raise ProbeFailure('Invalid local configuration')
    return validate_secret(protect(base64.b64decode(payload['ciphertext'], validate=True),
        encrypt=False).decode('ascii'))


def check_access(secret, *, opener=None):
    secret = validate_secret(secret)
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    # A fresh random absent ID: no listing, creation or existing profile/data read.
    absent_id = 'p_' + ''.join(secrets.choice(ALPHABET) for _ in range(23))
    url = BASE + absent_id

    def status(token):
        request = urllib.request.Request(url, method='GET', headers={
            'Authorization': 'Bearer ' + token, 'Accept': 'application/json',
            'User-Agent': 'FinCopilot-Sandbox-Access-Probe/1.0'})
        try:
            with opener.open(request, timeout=12) as response:
                return response.status  # Do not read or log any body/headers.
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()
            return code
        except Exception:
            return 'transport_error'

    negative = status('invalid-synthetic-probe-token')
    positive = status(secret) if negative == 401 else 'not_run'
    return {'invalid_credential_status': negative, 'sandbox_credential_status': positive,
        'access_verified': negative == 401 and positive == 404,
        'mode_verified_by': 'operator Dashboard check, not API hostname',
        'financial_data_read': False, 'resources_created': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verified-sandbox', action='store_true',
        help='Confirm this exact key belongs to a Dashboard-verified SANDBOX Environment')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--save-local', action='store_true', help='Save verified key with Windows DPAPI')
    group.add_argument('--use-local', action='store_true', help='Read previously saved DPAPI key')
    args = parser.parse_args(argv)
    if not args.verified_sandbox:
        print('Refused: verify SANDBOX mode and the matching key in Dashboard first.')
        return 2
    try:
        if args.save_local and (os.name != 'nt' or LOCAL.exists()):
            raise ProbeFailure('Local storage unavailable or already exists')
        if args.use_local:
            secret = load_secret()
        else:
            if not sys.stdin.isatty():
                raise ProbeFailure('Use an interactive terminal for hidden credential input')
            with warnings.catch_warnings():
                warnings.simplefilter('error', getpass.GetPassWarning)
                secret = validate_secret(getpass.getpass('Existing Quiltt SANDBOX API secret (hidden): '))
        result = check_access(secret)
        if result['access_verified'] and args.save_local:
            save_secret(secret)
            result['local_storage'] = 'Windows current-user DPAPI; ignored artifacts file'
        print(json.dumps(result))
        return 0 if result['access_verified'] else 1
    except (Exception, KeyboardInterrupt):
        # Provider errors, input, paths and credentials never enter exception output.
        print('Access setup failed or cancelled; no passing API result claimed.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
