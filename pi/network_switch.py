#!/usr/bin/python3
"""Fixed Pi network operations; no SSIDs/passwords in arguments or logs."""
import os, subprocess, sys

def switch(mode, run=subprocess.run):
    if mode not in ('wifi', 'hotspot'): raise ValueError('Invalid network mode')
    def activate(profile, seconds):
        run(['nmcli', '--wait', str(seconds), 'connection', 'up', profile],
            check=True, capture_output=True, text=True, timeout=seconds+10)
    if mode == 'wifi':
        try:
            activate('pedalbridge-client', 30)
            return 'client'
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
    activate('pedalbridge-ap', 20)
    return 'hotspot'

if __name__ == '__main__':
    if os.geteuid() != 0 or len(sys.argv) != 2: sys.exit('Administrator network operation required')
    import fcntl
    try:
        with open('/run/pedalbridge-network.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            print('PedalBridge network mode: '+switch(sys.argv[1]))
    except Exception: sys.exit('Network activation failed; inspect local network status')
