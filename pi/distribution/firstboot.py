#!/usr/bin/python3
"""Finish a clean image after Raspberry Pi Imager creates its owner's login.

No shared passwords/accounts, no filesystem resize, no clone of an existing Pi.
Country must be supplied by the setup wizard on the FAT boot partition.
"""
import json,os,re,secrets,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from live_config import atomic,configure

def prepare(root,admin,country):
    root=Path(root)
    if not (root/'etc/pedalbridge-distribution-image').is_file():raise ValueError('Not a distribution image')
    countries={line.split('\t')[0] for line in (root/'usr/share/zoneinfo/iso3166.tab').read_text().splitlines() if line and not line.startswith('#')}
    if country not in countries:raise ValueError('Choose a valid Wi-Fi country in the setup wizard')
    if not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}',admin) or admin in ('root','pedalbridge'):raise ValueError('An owner login is required')
    rows=[line.split(':') for line in (root/'etc/passwd').read_text().splitlines()]
    if not any(row[0]==admin and len(row)==7 and 1000<=int(row[2])<65534 and row[6] not in ('/usr/sbin/nologin','/bin/false') for row in rows):raise ValueError('Finish Raspberry Pi Imager username and SSH setup first')
    profile=root/'etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection'
    if not profile.exists():
        configure(root,admin,{'ssid':'PedalBridge-'+secrets.token_hex(2).upper(),'wifiPassword':secrets.token_urlsafe(15)})
    else:
        # Never overwrite a device's existing hotspot or helper identity on retry.
        atomic(root/'etc/sudoers.d/pedalbridge-dashboard',f'{admin} ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-admin\n',0o440)
    atomic(root/'etc/modprobe.d/pedalbridge-country.conf','options cfg80211 ieee80211_regdom='+country+'\n',0o644)
    atomic(root/'etc/pedalbridge/setup-complete.json',json.dumps({'schema':1,'country':country})+'\n',0o600)
    return profile

def main():
    if os.geteuid()!=0:raise ValueError('First-boot service requires root')
    setup=json.loads(Path('/boot/firmware/pedalbridge-setup.json').read_text())
    if set(setup)!={'schema','admin','country'} or setup['schema']!=1:raise ValueError('Setup file is missing or unsupported')
    profile=prepare('/',setup['admin'],setup['country'])
    # Typed commands only; no secrets in argv or journal output.
    subprocess.run(['visudo','-cf','/etc/sudoers.d/pedalbridge-dashboard'],check=True,capture_output=True)
    subprocess.run(['iw','reg','set',setup['country']],check=True,capture_output=True)
    subprocess.run(['nmcli','connection','load',str(profile)],check=True,capture_output=True)
    subprocess.run(['chown','root:pedalbridge','/etc/pedalbridge','/etc/pedalbridge/config.json'],check=True)
    subprocess.run(['chmod','750','/etc/pedalbridge'],check=True)
    subprocess.run(['chmod','640','/etc/pedalbridge/config.json'],check=True)
    atomic(Path('/var/lib/pedalbridge-image-ready'),'ready\n',0o600)
    print('PedalBridge first setup completed. Choose this helper from the tablet app.')
if __name__=='__main__':
    try:main()
    except Exception:sys.exit('PedalBridge setup is incomplete. Complete Imager username/SSH options and copy the wizard setup file to the boot partition. Existing networks and logins were not replaced.')
