#!/usr/bin/python3
"""Retain Imager's country without running raspi-config inside a generator.

The stock Netplan country hook can wait on PID 1 while PID 1 waits for Netplan.
Use the same persistent kernel country setting before cloud-init reads its seed.
Leave all other seed bytes, including the chosen network, unchanged.
"""
import os,re,subprocess,sys
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from live_config import atomic

def prepare(root='/'):
    root=Path(root)
    if not (root/'etc/pedalbridge-distribution-image').is_file():raise ValueError('Not a distribution image')
    seed=root/'boot/firmware/network-config'
    if not seed.exists():return None
    if seed.stat().st_size>256*1024:raise ValueError('Network seed is too large')
    text=seed.read_bytes().decode('utf-8');data=yaml.safe_load(text) or {}
    network=data.get('network',data) if isinstance(data,dict) else {}
    radios=network.get('wifis',{}) if isinstance(network,dict) else {}
    countries=[v['regulatory-domain'] for v in radios.values() if isinstance(v,dict) and 'regulatory-domain' in v] if isinstance(radios,dict) else []
    if not countries:return None
    valid={line.split('\t')[0] for line in (root/'usr/share/zoneinfo/iso3166.tab').read_text().splitlines() if line and not line.startswith('#')}
    if any(not isinstance(c,str) or c not in valid for c in countries) or len(set(countries))!=1:raise ValueError('Choose one valid Wi-Fi country in Imager')
    country=countries[0]
    pattern=re.compile(r'^[ \t]+regulatory-domain:[ \t]*(?:'+country+'|"'+country+'"|\''+country+r"\')[ \t]*(?:#[^\r\n]*)?(?:\r?\n|$)",re.M)
    cleaned,count=pattern.subn('',text)
    if count!=len(countries):raise ValueError('Use the standard Imager country setup')
    cmdline=root/'boot/firmware/cmdline.txt'
    before=cmdline.read_text().strip()
    before=re.sub(r'(?:^|\s)cfg80211\.ieee80211_regdom=\S+','',before).strip()
    # Persist country before removing Netplan's duplicate country hook.
    atomic(root/'etc/modprobe.d/pedalbridge-country.conf','options cfg80211 ieee80211_regdom='+country+'\n',0o644)
    atomic(cmdline,before+' cfg80211.ieee80211_regdom='+country+'\n',0o644)
    atomic(seed,cleaned,0o600)
    return country

if __name__=='__main__':
    try:
        if os.geteuid()!=0:raise ValueError('Root is required')
        country=prepare()
        if country:
            subprocess.run(['iw','reg','set',country],check=False,capture_output=True,timeout=5)
    except Exception:sys.exit('PedalBridge could not prepare the Wi-Fi country. Complete the normal Raspberry Pi Imager setup pages.')
