#!/usr/bin/python3
"""Small credential-free first-boot report readable on the FAT boot volume."""
import json, os, platform, subprocess, sys
from pathlib import Path
from image_settings import atomic

def command(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=3)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired): return None

def snapshot(stage):
    if stage not in ('starting', 'wifi-requested', 'complete', 'failed'):
        raise ValueError('Invalid boot stage')
    return dict(imageVersion='0.3.1', stage=stage, kernel=platform.release(),
        rootReadOnly=bool(os.statvfs('/').f_flag & os.ST_RDONLY),
        wifiDevicePresent=Path('/sys/class/net/wlan0').exists(),
        wifiRadio=command(['nmcli', 'radio', 'wifi']),
        hotspotState=command(['nmcli', '-g', 'GENERAL.STATE', 'connection', 'show', 'pedalbridge-ap']),
        voltageFlags=command(['vcgencmd', 'get_throttled']))

def write_report(boot, data):
    boot = Path(boot)
    if not os.path.ismount(boot): return False
    atomic(boot/'pedalbridge-boot-status.json', json.dumps(data, indent=2)+'\n', None)
    return True

if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(2)
    write_report('/boot/firmware', snapshot(sys.argv[1]))
