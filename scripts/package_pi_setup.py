"""Build the guided installer ZIP from the reviewed public source allowlist."""
import argparse,hashlib,json,pathlib,stat,subprocess,sys,tarfile,zipfile
root=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output-dir',type=pathlib.Path,required=True);a=p.parse_args();a.output_dir.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(root/'scripts/package_installers.py'),'--source-only','--output-dir',str(a.output_dir)],check=True)
source=a.output_dir/'PedalBridge-Pi-0.5.3-installer.tar.gz';dest=a.output_dir/'PedalBridge-Pi-Setup.zip'
with tarfile.open(source) as tar,zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
 for member in tar.getmembers():
  assert member.isfile() and member.name.startswith('PedalBridge/') and '..' not in pathlib.Path(member.name).parts
  entry=zipfile.ZipInfo(member.name,date_time=(2026,1,1,0,0,0));entry.create_system=3;entry.external_attr=(stat.S_IFREG|member.mode)<<16;entry.compress_type=zipfile.ZIP_DEFLATED
  archive.writestr(entry,tar.extractfile(member).read())
with zipfile.ZipFile(dest) as archive:
 assert archive.testzip() is None
 manifest=json.loads(archive.read('PedalBridge/SOURCE-SHA256.json'))
 for name,expected in manifest.items():assert hashlib.sha256(archive.read('PedalBridge/'+name)).hexdigest()==expected
 assert archive.getinfo('PedalBridge/install.sh').external_attr>>16&0o111
digest=hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()
(a.output_dir/'SHA256SUMS.txt').write_text(digest+'  '+dest.name+'\n')
print('Guided installer ZIP verified:',dest.name,dest.stat().st_size,digest)
