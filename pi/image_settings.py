#!/usr/bin/python3
"""Offline image settings. Never guesses a host root or boot volume."""
import argparse, configparser, io, os, tempfile
from pathlib import Path

def atomic(path, text, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        if mode is not None: os.fchmod(fd, mode)
        with os.fdopen(fd, 'w') as out:
            out.write(text); out.flush(); os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)

def configure_root(root):
    root = Path(root)
    if not (root/'etc/pedalbridge-image-build').is_file():
        raise ValueError('Not a marked offline PedalBridge image root')
    path = root/'var/lib/NetworkManager/NetworkManager.state'
    state = configparser.ConfigParser(interpolation=None)
    state.optionxform = str
    state.read(path)
    if not state.has_section('main'): state.add_section('main')
    state['main']['NetworkingEnabled'] = 'true'
    state['main']['WirelessEnabled'] = 'true'
    out = io.StringIO(); state.write(out)
    atomic(path, out.getvalue())
    atomic(root/'etc/pedalbridge/image-version', '0.3.1\n', 0o644)

def configure_boot(boot):
    boot = Path(boot)
    if not (boot/'kernel_2712.img').is_file() or not (boot/'bcm2712-rpi-5-b.dtb').is_file():
        raise ValueError('Not a Raspberry Pi 5 boot volume')
    path = boot/'cmdline.txt'; tokens = path.read_text().split()
    if not any(t.startswith('root=PARTUUID=') for t in tokens):
        raise ValueError('Missing Pi root partition identity')
    atomic(path, ' '.join(t for t in tokens if t != 'resize')+'\n', None)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path); parser.add_argument('--boot', type=Path)
    args = parser.parse_args()
    if not args.root and not args.boot: parser.error('Choose an explicit image root or boot volume')
    if args.root: configure_root(args.root)
    if args.boot: configure_boot(args.boot)
