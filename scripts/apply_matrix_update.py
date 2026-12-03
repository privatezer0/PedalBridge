#!/usr/bin/env python3
"""Apply the three-file Matrix hotfix without changing appliance configuration."""
import ast,hashlib,json,os,platform,shutil,subprocess,tempfile,time
from pathlib import Path

def digest(data):return hashlib.sha256(data).hexdigest()
def apply(package,source=Path('/opt/pedalbridge/source'),backups=Path('/var/backups/pedalbridge-matrix')):
    manifest=json.loads((package/'matrix-update.json').read_text())
    paths={'pedalbridge/__init__.py','pedalbridge/server.py','pedalbridge/midi.py'}
    if set(manifest)!=paths:raise RuntimeError('Unexpected update contents')
    updates={}
    for name,hashes in manifest.items():
        target=source/name;payload=(package/name).read_bytes();current=target.read_bytes()
        ast.parse(payload)
        baselines=hashes['before'] if isinstance(hashes['before'],list) else [hashes['before']]
        if digest(payload)!=hashes['after'] or digest(current) not in baselines+[hashes['after']]:
            raise RuntimeError('Source differs from the supported baseline; no files changed')
        updates[name]=(target,payload)
    backup=backups/time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());backup.mkdir(parents=True,mode=0o700)
    for name,(target,_) in updates.items():
        saved=backup/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
    def replace(target,payload):
        info=target.stat();fd,temporary=tempfile.mkstemp(prefix='.matrix-update-',dir=target.parent)
        try:
            with os.fdopen(fd,'wb') as output:output.write(payload);output.flush();os.fsync(output.fileno())
            os.chmod(temporary,info.st_mode&0o777);os.chown(temporary,info.st_uid,info.st_gid);os.replace(temporary,target)
        finally:
            if os.path.exists(temporary):os.unlink(temporary)
    try:
        for target,payload in updates.values():replace(target,payload)
        subprocess.run(['systemctl','restart','pedalbridge.service'],check=True)
        time.sleep(2)
        subprocess.run(['systemctl','is-active','--quiet','pedalbridge.service'],check=True)
    except BaseException:
        for name,(target,_) in updates.items():replace(target,(backup/name).read_bytes())
        subprocess.run(['systemctl','restart','pedalbridge.service'],check=False)
        raise
    print('Matrix update installed; PedalBridge service active. Configuration preserved.')
if __name__=='__main__':
    if os.geteuid()!=0 or platform.system()!='Linux' or platform.machine()!='aarch64':
        raise SystemExit('Run sudo python3 apply_matrix_update.py on the existing 64-bit Pi appliance.')
    apply(Path(__file__).resolve().parent)
