#!/usr/bin/python3
"""Configure only PedalBridge-owned files on an already working Pi."""
import argparse
import json
import os
import re
import tempfile
from pathlib import Path


def atomic(path, text, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'w') as output:
            output.write(text)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def ap_profile(data):
    if set(data) != {'ssid', 'wifiPassword'}:
        raise ValueError('Expected only hotspot name and password')
    ssid, password = data['ssid'], data['wifiPassword']
    if not all(isinstance(value, str) for value in (ssid, password)):
        raise ValueError('Invalid hotspot settings')
    if not 1 <= len(ssid.encode()) <= 32 or not 8 <= len(password.encode()) <= 63:
        raise ValueError('Invalid hotspot name or password length')
    if any(value != value.strip() or any(ord(c) < 32 or c == '\\' for c in value)
           for value in (ssid, password)):
        raise ValueError('Unsupported hotspot characters')
    return (f'[connection]\nid=pedalbridge-ap\ntype=wifi\ninterface-name=wlan0\n'
            'autoconnect=true\nautoconnect-priority=100\n\n'
            f'[wifi]\nmode=ap\nband=bg\nchannel=6\nhidden=false\npowersave=2\nssid={ssid}\n\n'
            f'[wifi-security]\nkey-mgmt=wpa-psk\nproto=rsn\npsk={password}\n\n'
            '[ipv4]\nmethod=shared\naddress1=10.77.0.1/24\n\n[ipv6]\nmethod=disabled\n')


def configure(root, admin, data):
    profile = ap_profile(data)
    if not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}', admin):
        raise ValueError('Invalid administrator account')
    root = Path(root)
    directory = root / 'etc/pedalbridge'
    directory.mkdir(parents=True, exist_ok=True, mode=0o750)
    config = directory / 'config.json'
    if not config.exists():
        atomic(config, json.dumps(dict(host='', port=2001, route='automatic'))+'\n')
    atomic(directory / 'ap.json', json.dumps(dict(ssid=data['ssid']))+'\n')
    path = root / 'etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection'
    atomic(path, profile)
    atomic(root / 'etc/sudoers.d/pedalbridge-dashboard',
           f'{admin} ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-admin\n', 0o440)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--provision', type=Path, required=True)
    parser.add_argument('--admin', required=True)
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('Administrator access required')
    configure('/', args.admin, json.loads(args.provision.read_text()))
    print('PedalBridge configuration prepared; credentials were not logged.')
