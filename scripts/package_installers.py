"""Package only public tracked source and a validated Mac app; never runtime state."""
from pathlib import Path
import argparse,gzip,hashlib,io,json,subprocess,tarfile,zipfile
p=argparse.ArgumentParser();p.add_argument('--version',default='0.5.3');p.add_argument('--source-only',action='store_true');p.add_argument('--app',type=Path);p.add_argument('--output-dir',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.output_dir or root/'build/Installers';out.mkdir(parents=True,exist_ok=True)
files=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().split('\0')
forbidden={'work','build','dist','.git','.venv','private','__pycache__'}
manifest={};members=[]
for name in files:
 if not name:continue
 path=root/name
 if forbidden.intersection(Path(name).parts) or path.suffix.lower() in {'.key','.pem','.p12','.jks','.keystore','.mobileprovision'}:raise RuntimeError('Private/build file in source allowlist: '+name)
 if not path.is_file() or path.is_symlink():raise RuntimeError('Unexpected source member: '+name)
 data=path.read_bytes();manifest[name]=hashlib.sha256(data).hexdigest();members.append((name,data,0o755 if path.stat().st_mode&0o111 else 0o644))
members.append(('SOURCE-SHA256.json',(json.dumps(manifest,indent=2)+'\n').encode(),0o644))
archive=out/f'PedalBridge-Pi-{a.version}-installer.tar.gz'
with archive.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as gz,tarfile.open(fileobj=gz,mode='w') as tar:
 for name,data,mode in sorted(members):
  info=tarfile.TarInfo('PedalBridge/'+name);info.size=len(data);info.mode=mode;info.uid=info.gid=info.mtime=0;tar.addfile(info,io.BytesIO(data))
with tarfile.open(archive) as tar:
 for name,data,mode in members:assert tar.extractfile('PedalBridge/'+name).read()==data
with archive.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
print(archive.name,archive.stat().st_size,digest)
if a.source_only:raise SystemExit(0)
app=a.app or root/'build/PedalBridge.app';subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
for name in ['auth.json','connection.json','config.toml','ap.json','config.json']:
 if any(app.rglob(name)):raise RuntimeError('Runtime state found in Mac bundle: '+name)
mac=out/f'PedalBridge-Mac-{a.version}-arm64.zip';subprocess.run(['ditto','-c','-k','--keepParent',str(app),str(mac)],check=True)
with zipfile.ZipFile(mac) as z:assert z.testzip() is None
for path in [mac]:
 with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
 print(path.name,path.stat().st_size,digest)
