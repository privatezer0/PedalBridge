#!/usr/bin/python3
"""Fixed owner-appliance operations. Request on stdin; never print credentials."""
import fcntl,json,os,subprocess,sys,tempfile
from pathlib import Path

PROFILE=Path('/etc/NetworkManager/system-connections/pedalbridge-client.nmconnection')
def run(args,timeout=10):
    result=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=timeout)
    if result.returncode:raise RuntimeError('Network operation failed')
    return result.stdout.strip()
def state():
    try:name=run(['nmcli','-g','GENERAL.CONNECTION','device','show','wlan0'])
    except Exception:name='--'
    from appliance_account import available
    ssh_owner=Path('/var/lib/pedalbridge/ssh-owner.json')
    try:owner=json.loads(ssh_owner.read_text()).get('username','')
    except (OSError,ValueError):owner=''
    try:
        rows=json.loads(run(['ip','-j','address','show','up']))
        lan=[a['local'] for r in rows if r.get('ifname','').startswith(('eth','en')) for a in r.get('addr_info',[]) if a.get('family')=='inet']
    except Exception:lan=[]
    return {'connected':name not in ('','--'),'profile':'hotspot' if name=='pedalbridge-ap' else 'home','name':run(['nmcli','-g','802-11-wireless.ssid','connection','show',name]) if name not in ('','--') else '', 'dashboard':subprocess.run(['systemctl','is-active','--quiet','cockpit.socket'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0,'canName':True,'sshSetupAvailable':available(),'sshConfigured':bool(owner),'sshUser':owner,'lanAddresses':lan}
def scan():
    import re
    raw=run(['nmcli','-t','-f','SSID,SIGNAL,SECURITY','device','wifi','list','ifname','wlan0','--rescan','yes'],20)
    rows={}
    for line in raw.splitlines():
        fields=re.split(r'(?<!\\):',line)
        if len(fields)!=3:continue
        ssid=fields[0].replace('\\:',':').replace('\\\\','\\')
        if not ssid:continue
        try:signal=int(fields[1])
        except ValueError:continue
        if ssid not in rows or signal>rows[ssid]['signal']:rows[ssid]={'name':ssid,'signal':signal,'secure':fields[2] not in ('','--')}
    return {'networks':sorted(rows.values(),key=lambda r:-r['signal'])[:20]}
def connect(request):
    ssid=request.get('ssid');password=request.get('password','')
    if not isinstance(ssid,str) or not 1<=len(ssid.encode())<=32 or not isinstance(password,str) or (password and not 8<=len(password)<=63) or any(c in password for c in '\n\r\0'):raise ValueError('Invalid Wi-Fi settings')
    if Path('/etc/pedalbridge-appliance-image').exists():
        import secrets
        from live_config import atomic,ap_profile
        country=request.get('country','US')
        countries={line.split('\t')[0] for line in Path('/usr/share/zoneinfo/iso3166.tab').read_text().splitlines() if line and not line.startswith('#')}
        if country not in countries:raise ValueError('Choose a valid two-letter Wi-Fi country')
        atomic(Path('/etc/modprobe.d/pedalbridge-country.conf'),'options cfg80211 ieee80211_regdom='+country+'\n')
        run(['iw','reg','set',country]);run(['rfkill','unblock','wifi'])
        hotspot=Path('/etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection')
        if not hotspot.exists():
            data={'ssid':'PedalBridge-'+secrets.token_hex(2).upper(),'wifiPassword':secrets.token_urlsafe(15)}
            atomic(hotspot,ap_profile(data));run(['nmcli','connection','load',str(hotspot)])
    previous=PROFILE.read_bytes() if PROFILE.exists() else None
    import uuid,configparser
    identifier=str(uuid.uuid4())
    if previous:
        try:
            old=configparser.RawConfigParser();old.read_string(previous.decode());identifier=str(uuid.UUID(old['connection']['uuid']))
        except (ValueError,KeyError,UnicodeError,configparser.Error):pass
    # Byte-array SSID avoids keyfile escaping/injection and preserves Unicode.
    data='[connection]\nid=pedalbridge-client\nuuid='+identifier+'\ntype=wifi\ninterface-name=wlan0\nautoconnect=true\nautoconnect-priority=100\n\n[wifi]\nmode=infrastructure\nssid='+''.join(str(b)+';' for b in ssid.encode())+'\npowersave=2\n\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n'
    if password:data+='\n[wifi-security]\nkey-mgmt=wpa-psk\npsk='+password.replace('\\','\\\\').replace(' ','\\s')+'\n'
    def write(value):
        fd,path=tempfile.mkstemp(prefix='.pedalbridge-',dir=PROFILE.parent)
        try:
            with os.fdopen(fd,'wb') as stream:stream.write(value);stream.flush();os.fsync(stream.fileno())
            os.replace(path,PROFILE)
        finally:
            if os.path.exists(path):os.unlink(path)
    try:
        write(data.encode());run(['nmcli','connection','load',str(PROFILE)])
        run(['nmcli','--wait','25','connection','up','pedalbridge-client'],35)
    except Exception:
        if previous is not None:
            write(previous)
            try:run(['nmcli','connection','load',str(PROFILE)]);run(['nmcli','--wait','20','connection','up','pedalbridge-client'],30)
            except Exception:pass
        else:
            PROFILE.unlink(missing_ok=True)
            try:run(['nmcli','connection','reload'])
            except Exception:pass
        raise RuntimeError('Could not join Wi-Fi; previous configuration restored') from None
    return state()
def main():
    if os.geteuid()!=0:raise ValueError('Service operation unavailable')
    data=sys.stdin.buffer.read(4097)
    if len(data)>4096:raise ValueError('Request too large')
    request=json.loads(data);action=request.get('action')
    if action=='status':return state()
    if action=='sshSetup':
        from appliance_account import configure
        return configure(request.get('username'),request.get('sshPassword'))
    if action=='scan':return scan()
    if action=='connect':return connect(request)
    if action=='restart':
        run(['systemctl','--no-block','restart','pedalbridge.service']);return {'restarting':True}
    if action=='dashboard':
        enabled=request.get('enabled')
        if type(enabled) is not bool:raise ValueError('Invalid dashboard setting')
        if enabled:run(['systemctl','start','cockpit.socket'])
        else:run(['systemctl','stop','cockpit.socket','cockpit.service'],20)
        return state()
    raise ValueError('Unsupported appliance operation')
if __name__=='__main__':
    try:
        with open('/run/pedalbridge-network.lock','w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            print(json.dumps(main(),separators=(',',':')))
    except Exception:
        print('{"error":"Appliance operation failed; previous connection is retained where possible."}');sys.exit(1)
