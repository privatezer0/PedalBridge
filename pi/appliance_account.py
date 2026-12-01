"""One-time owner SSH login on a blank appliance image; no shared password."""
import json,pathlib,re,subprocess

def validate(username,password):
    if not isinstance(username,str) or not re.fullmatch(r'[a-z][a-z0-9_-]{0,30}',username) or username in ('root','pedalbridge','pi'):
        raise ValueError('Choose a new login using lower-case letters and numbers.')
    if not isinstance(password,str) or not 8<=len(password)<=128 or any(c in password for c in '\r\n\0'):
        raise ValueError('Use a password of 8–128 characters.')

def available(root=pathlib.Path('/')):
    root=pathlib.Path(root)
    if not (root/'etc/pedalbridge-appliance-image').is_file() or (root/'var/lib/pedalbridge/ssh-owner.json').exists():return False
    for line in (root/'etc/passwd').read_text().splitlines():
        row=line.split(':')
        if len(row)==7 and 1000<=int(row[2])<65534 and row[6] not in ('/usr/sbin/nologin','/bin/false'):return False
    return True

def configure(username,password,root=pathlib.Path('/'),run=subprocess.run):
    validate(username,password);root=pathlib.Path(root)
    if not available(root):raise ValueError('An owner login already exists. Use that login for SSH.')
    if any(line.split(':',1)[0]==username for line in (root/'etc/passwd').read_text().splitlines()):raise ValueError('Choose a different SSH login name.')
    run(['useradd','--create-home','--shell','/bin/bash','--groups','sudo,adm',username],check=True,capture_output=True,timeout=20)
    try:
        # Password is stdin only, never an argument, file, log or API response.
        run(['chpasswd'],input=username+':'+password+'\n',text=True,check=True,capture_output=True,timeout=20)
    except Exception:
        # A failed password leaves the new account locked; never reset an old account.
        raise RuntimeError('The SSH login was not completed. Check the Pi locally before trying again.') from None
    # Remove only the stock unconfigured-user notice after successful setup.
    banner=root/'etc/ssh/sshd_config.d/rename_user.conf'
    if banner.is_file() and banner.read_text().strip()=='Banner /usr/share/userconf-pi/sshd_banner':banner.unlink()
    path=root/'var/lib/pedalbridge/ssh-owner.json';path.parent.mkdir(parents=True,exist_ok=True)
    from live_config import atomic
    atomic(path,json.dumps({'username':username})+'\n',0o600)
    atomic(root/'etc/sudoers.d/pedalbridge-dashboard',username+' ALL=(root) NOPASSWD: /usr/local/sbin/pedalbridge-admin\n',0o440)
    return {'sshConfigured':True,'sshUser':username}
