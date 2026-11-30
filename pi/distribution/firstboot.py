#!/usr/bin/python3
"""Finish a clean image after Raspberry Pi Imager creates its owner's login.

No shared passwords/accounts, no filesystem resize, no clone of an existing Pi.
Account and country come from the standard Raspberry Pi Imager setup pages.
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

def imager_wifi_names(root):
    import yaml
    p=Path(root)/'boot/firmware/network-config'
    if not p.exists() or p.stat().st_size>256*1024:return set()
    data=yaml.safe_load(p.read_text()) or {}
    if not isinstance(data,dict):return set()
    network=data.get('network',data)
    radios=network.get('wifis',{}) if isinstance(network,dict) else {}
    radio=radios.get('wlan0',{}) if isinstance(radios,dict) else {}
    points=radio.get('access-points',{}) if isinstance(radio,dict) else {}
    return {name for name in points if isinstance(name,str)} if isinstance(points,dict) else set()

def retain_imager_home(run=subprocess.run,root='/'):
    """Copy only the active infrastructure profile into the helper's named slot.

    Keep Imager's original profile and UUID untouched. Credentials remain local
    in NetworkManager's protected store, never in commands or logs.
    """
    def query(args):
        r=run(['nmcli','-g',*args],check=False,capture_output=True,text=True,timeout=10)
        return r.stdout.strip() if r.returncode==0 else ''
    saved=query(['connection.id','connection','show','pedalbridge-client'])
    if saved!='pedalbridge-client':
        import uuid
        active=query(['GENERAL.CON-UUID','device','show','wlan0'])
        try:active=str(uuid.UUID(active))
        except ValueError:active=''
        if active and query(['802-11-wireless.mode','connection','show','uuid',active]) not in ('','infrastructure'):active=''
        if not active:
            # First boot may happen away from home. Retain only the exact
            # network chosen in Imager, even when it has never connected.
            names=imager_wifi_names(root);matches=[]
            if not names:return False
            for value in query(['UUID','connection','show']).splitlines()[:32]:
                try:identifier=str(uuid.UUID(value))
                except ValueError:continue
                if query(['connection.type','connection','show','uuid',identifier])!='802-11-wireless':continue
                if query(['connection.interface-name','connection','show','uuid',identifier]) not in ('','wlan0'):continue
                if query(['802-11-wireless.mode','connection','show','uuid',identifier]) not in ('','infrastructure'):continue
                if query(['802-11-wireless.ssid','connection','show','uuid',identifier]) in names:matches.append(identifier)
            if len(matches)!=1:return False
            active=matches[0]
        run(['nmcli','connection','clone','uuid',active,'pedalbridge-client'],check=True,capture_output=True,text=True,timeout=15)
    run(['nmcli','connection','modify','pedalbridge-client','connection.autoconnect-priority','200'],check=True,capture_output=True,text=True,timeout=10)
    return True

def imager_setup(root):
    """Use only Imager's chosen login and country; never copy network secrets."""
    root=Path(root)
    legacy=root/'boot/firmware/pedalbridge-setup.json'
    if legacy.exists():
        value=json.loads(legacy.read_text())
        if set(value)!={'schema','admin','country'} or value['schema']!=1:raise ValueError('Unsupported setup file')
        return value
    users=[]
    for line in (root/'etc/passwd').read_text().splitlines():
        row=line.split(':')
        if len(row)==7 and 1000<=int(row[2])<65534 and row[0]!='pedalbridge' and row[6] not in ('/usr/sbin/nologin','/bin/false'):
            users.append(row[0])
    if len(users)!=1:raise ValueError('Choose your own login in Raspberry Pi Imager')
    country=None
    for path in ('boot/firmware/cmdline.txt','proc/cmdline'):
        p=root/path
        if p.exists():
            match=re.search(r'(?:^|\s)cfg80211\.ieee80211_regdom=([A-Z]{2})(?:\s|$)',p.read_text())
            if match:country=match[1];break
    if country is None:
        import yaml
        p=root/'boot/firmware/network-config'
        if p.exists() and p.stat().st_size<=256*1024:
            data=yaml.safe_load(p.read_text()) or {}
            if isinstance(data,dict):
                network=data.get('network',data)
                if isinstance(network,dict):
                    radios=network.get('wifis',{})
                    if isinstance(radios,dict):
                        countries={r.get('regulatory-domain') for r in radios.values() if isinstance(r,dict) and isinstance(r.get('regulatory-domain'),str)}
                        if len(countries)==1:country=countries.pop()
    if country is None:raise ValueError('Choose your Wi-Fi country in Raspberry Pi Imager')
    return {'schema':1,'admin':users[0],'country':country}

def main():
    if os.geteuid()!=0:raise ValueError('First-boot service requires root')
    setup=imager_setup('/')
    profile=prepare('/',setup['admin'],setup['country'])
    subprocess.run(['visudo','-cf','/etc/sudoers.d/pedalbridge-dashboard'],check=True,capture_output=True)
    # Provisioning also works without a radio attached (e.g. Ethernet setup).
    # Radio readiness is reported by the normal workers; it must not block USB.
    subprocess.run(['iw','reg','set',setup['country']],check=False,capture_output=True)
    for radio in ('wifi','bluetooth'):
        subprocess.run(['rfkill','unblock',radio],check=False,capture_output=True)
    subprocess.run(['nmcli','connection','load',str(profile)],check=True,capture_output=True)
    retain_imager_home()
    subprocess.run(['chown','root:pedalbridge','/etc/pedalbridge','/etc/pedalbridge/config.json'],check=True)
    subprocess.run(['chmod','750','/etc/pedalbridge'],check=True)
    subprocess.run(['chmod','640','/etc/pedalbridge/config.json'],check=True)
    atomic(Path('/var/lib/pedalbridge-image-ready'),'ready\n',0o600)
    print('PedalBridge first setup completed. Choose this helper from the tablet app.')
if __name__=='__main__':
    try:main()
    except Exception:sys.exit('PedalBridge setup is incomplete. Choose a login, Wi-Fi country and SSH options in Raspberry Pi Imager. Existing networks and logins were not replaced.')
