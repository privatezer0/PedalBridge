#!/usr/bin/python3
"""Musician-facing setup on stock Raspberry Pi OS. No bundled accounts/secrets."""
import argparse,getpass,os,pathlib,pwd,re,shutil,socket,subprocess,sys,time,uuid
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))

def command(args,check=True,timeout=30):
    result=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if check and result.returncode:raise RuntimeError('A setup command could not finish')
    return result.stdout.strip()

def valid_name(value):
    value=value.strip().lower()
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',value):
        raise ValueError('Use 1–63 letters, numbers or dashes for the name')
    return value

def valid_country(value):
    value=value.strip().upper()
    countries={line.split('\t')[0] for line in pathlib.Path('/usr/share/zoneinfo/iso3166.tab').read_text().splitlines() if line and not line.startswith('#')}
    if value not in countries:raise ValueError('Choose a valid two-letter Wi-Fi country')
    return value

def current_wifi(run=command):
    try:
        identifier=str(uuid.UUID(run(['nmcli','-g','GENERAL.CON-UUID','device','show','wlan0'])))
        mode=run(['nmcli','-g','802-11-wireless.mode','connection','show','uuid',identifier])
        if mode not in ('','infrastructure'):return None
        ssid=run(['nmcli','--escape','no','-g','802-11-wireless.ssid','connection','show','uuid',identifier])
        return (identifier,ssid) if ssid else None
    except (ValueError,RuntimeError,subprocess.TimeoutExpired):return None

def remember_wifi(current,run=command):
    if not current:return False
    existing=run(['nmcli','-g','connection.id','connection','show','pedalbridge-client'],check=False)
    if existing!='pedalbridge-client':run(['nmcli','connection','clone','uuid',current[0],'pedalbridge-client'])
    run(['nmcli','connection','modify','pedalbridge-client','connection.autoconnect-priority','200'])
    return True

def join_wifi(ssid,password,previous,run=command,connect=None):
    if not 1<=len(ssid.encode())<=32 or any(c in ssid for c in '\r\n\0'):
        raise ValueError('Wi-Fi name must be 1–32 bytes')
    if password and (not 8<=len(password)<=63 or any(c in password for c in '\r\n\0')):
        raise ValueError('Wi-Fi password must be 8–63 characters, or blank for an open network')
    if connect is None:
        from tablet_settings import connect
    try:connect({'ssid':ssid,'password':password})
    except Exception:
        if previous:
            try:run(['nmcli','--wait','20','connection','up','uuid',previous[0]],timeout=30)
            except Exception:pass
        raise RuntimeError('Could not join Wi-Fi. Check the name and password; the previous network was kept.') from None
    run(['nmcli','connection','modify','pedalbridge-client','connection.autoconnect-priority','200'])

def rename(name,root='/',run=command):
    name=valid_name(name);root=pathlib.Path(root)
    old=socket.gethostname().split('.')[0]
    for relative in ('etc/hostname','etc/hosts','etc/cloud/templates/hosts.debian.tmpl'):
        path=root/relative
        if path.exists():
            backup=root/'var/backups/pedalbridge-setup'/time.strftime('%Y%m%dT%H%M%S')
            backup.mkdir(parents=True,exist_ok=True,mode=0o700)
            shutil.copy2(path,backup/path.name)
    run(['hostnamectl','set-hostname',name])
    # Stock cloud-init explicitly requires template edits for persistent hosts
    # changes. Keep its provisioning enabled and leave every other line intact.
    for relative in ('etc/hosts','etc/cloud/templates/hosts.debian.tmpl'):
        hosts=root/relative
        if not hosts.exists():continue
        lines=hosts.read_text().splitlines(keepends=True);updated=[]
        for line in lines:
            if re.match(r'^\s*127\.0\.1\.1\s',line):
                body,sep,comment=line.partition('#')
                if relative.endswith('.tmpl'):body=re.sub(r'\{\{[^{}]*\}\}','',body)
                tokens=body.split()
                aliases=[t for t in tokens[1:] if t not in (old,name)]
                line='127.0.1.1\t'+' '.join([name,*aliases])+(' #'+comment.rstrip('\n') if sep else '')+'\n'
            updated.append(line)
        hosts.write_text(''.join(updated))

def choices(args,current,read=input,secret=getpass.getpass):
    name=args.name or socket.gethostname().split('.')[0]
    country=args.country or 'US'
    if not args.non_interactive:
        print('\nPedalBridge setup\nConnect your pedal by USB when setup finishes.\n')
        while True:
            try:name=valid_name(read('What should this PedalBridge be called? ['+name+']: ') or name);break
            except ValueError as e:print(e)
        while True:
            try:country=valid_country(read('Wi-Fi country, two letters ['+country+']: ') or country);break
            except ValueError as e:print(e)
        default=current[1] if current else ''
        ssid=read('Which Wi-Fi should it join? ['+(default or 'leave unchanged')+']: ').strip()
        if not ssid or (current and ssid==current[1]):return name,country,None
        password=secret('Wi-Fi password (blank for an open network): ')
        return name,country,(ssid,password)
    if not args.name or not args.country or not args.keep_wifi:
        raise ValueError('Unattended setup needs --name, --country and --keep-wifi')
    return valid_name(name),valid_country(country),None

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name');parser.add_argument('--country')
    parser.add_argument('--non-interactive',action='store_true');parser.add_argument('--keep-wifi',action='store_true')
    args=parser.parse_args()
    if os.geteuid()!=0 or sys.platform!='linux' or os.uname().machine!='aarch64':
        raise ValueError('Run sudo bash install.sh on 64-bit Raspberry Pi OS')
    if not pathlib.Path('/etc/rpi-issue').is_file():raise ValueError('Use official Raspberry Pi OS Lite (64-bit) for this installer')
    admin=os.environ.get('PEDALBRIDGE_ADMIN') or os.environ.get('SUDO_USER','')
    if not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}',admin) or admin in ('root','pedalbridge'):
        raise ValueError('Run this using sudo from your normal Pi login')
    try:account=pwd.getpwnam(admin)
    except KeyError:raise ValueError('Your existing Pi login could not be found') from None
    if account.pw_uid<1000 or account.pw_shell.endswith(('nologin','false')):raise ValueError('Use your existing Pi login')
    current=current_wifi();name,country,network=choices(args,current)
    # These run after normal stock-OS startup, never inside a boot generator.
    command(['rfkill','unblock','wifi'],check=False)
    command(['raspi-config','nonint','do_wifi_country',country],check=False,timeout=45)
    if network:join_wifi(*network,current)
    else:remember_wifi(current)
    print('Installing PedalBridge. The first install can take several minutes. Wi-Fi passwords are not logged.',flush=True)
    env=dict(os.environ,PEDALBRIDGE_ADMIN=admin)
    subprocess.run(['bash',str(pathlib.Path(__file__).with_name('install.sh'))],env=env,check=True)
    rename(name)
    command(['systemctl','restart','avahi-daemon','pedalbridge.service'],timeout=45)
    print('\nReady. Choose '+name+' in QCPad or StadiumPad → Preferences → PedalBridge.\nIt will start automatically when the Pi starts.\nThe troubleshooting web page is off until you enable it from the tablet.\n')

if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:sys.exit('\nSetup stopped. Run the same command again to finish.')
    except Exception as e:
        if isinstance(e,(ValueError,RuntimeError)):sys.exit(str(e))
        sys.exit('Setup could not finish. Your existing Pi login is unchanged. Check the internet connection and run sudo bash install.sh again.')
