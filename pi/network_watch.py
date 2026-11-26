#!/usr/bin/python3
"""Prefer the saved home profile at boot; recover lost Wi-Fi with a hotspot.

Do not repeatedly evict hotspot clients to probe for home Wi-Fi during a gig.
Only PedalBridge's named wlan0 profiles are controlled.
"""
import subprocess


def maintain(boot=False, run=subprocess.run):
    def query(args):
        result = run(['nmcli', '-g', *args], capture_output=True, text=True,
                     timeout=10, check=False)
        return result.stdout.strip() if result.returncode == 0 else ''

    active = query(['GENERAL.CONNECTION', 'device', 'show', 'wlan0'])
    if active == 'pedalbridge-client':
        return 'client'
    if active not in ('', '--', 'pedalbridge-ap'):
        return 'unmanaged'  # Preserve any independently configured connection.
    if active == 'pedalbridge-ap' and not boot:
        return 'hotspot'
    saved = query(['connection.id', 'connection', 'show', 'pedalbridge-client'])
    # The switch helper shares a lock with dashboard operations. No credentials
    # or SSIDs enter these arguments, stdout or journal messages.
    mode = 'wifi' if saved == 'pedalbridge-client' else 'hotspot'
    run(['/usr/local/sbin/pedalbridge-network-switch', mode],
                 check=True, capture_output=True, text=True, timeout=85)
    return 'checked'


if __name__ == '__main__':
    import sys
    try:
        if sys.argv[1:] not in (['boot'], ['check']):
            raise ValueError('Choose boot or check')
        maintain(sys.argv[1] == 'boot')
        print('PedalBridge Wi-Fi recovery check completed.')
    except Exception:
        sys.exit('PedalBridge Wi-Fi recovery check failed; retry on next timer tick.')
