"""Copy a checksum-verified stock image; add only the public FAT card kit.

Operates on regular image files only, never disks. Root partition, original
provisioning and boot command line must remain byte-for-byte unchanged.
"""
import argparse,hashlib,json,pathlib,shutil,stat,struct,subprocess
from package_pi_card_files import validate

def digest_region(path,start,size):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        stream.seek(start)
        while size:
            data=stream.read(min(size,4*1024*1024))
            if not data:raise ValueError('Truncated image')
            h.update(data);size-=len(data)
    return h.hexdigest()

def build(base,expected,kit,output,mcopy='mcopy',mtype='mtype'):
    if not stat.S_ISREG(base.stat().st_mode) or base.suffix!='.img':raise ValueError('Use a regular official .img file')
    if output.exists() or output.suffix!='.img' or str(output).startswith('/dev/'):raise ValueError('Output must be a new regular .img file')
    size=base.stat().st_size
    if digest_region(base,0,size)!=expected:raise ValueError('Official stock image checksum does not match')
    files=validate(kit)
    with base.open('rb') as stream:mbr=stream.read(512)
    if mbr[510:512]!=b'\x55\xaa' or mbr[450] not in (0x0b,0x0c):raise ValueError('Expected official MBR/FAT image')
    start,sectors=struct.unpack_from('<II',mbr,454);start*=512;length=sectors*512
    if start<1024*1024 or start+length>size:raise ValueError('Invalid boot partition')
    output.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(base,output)
    import tempfile
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        for name,data in files.items():
            path=pathlib.Path(temporary)/name;path.write_bytes(data)
            subprocess.run([mcopy,'-o','-i',str(output)+'@@'+str(start),str(path),'::'+name],check=True)
            actual=subprocess.check_output([mtype,'-i',str(output)+'@@'+str(start),'::'+name])
            if actual!=data:raise ValueError('Card-file readback failed')
    for offset,count in [(0,start),(start+length,size-start-length)]:
        if digest_region(base,offset,count)!=digest_region(output,offset,count):raise ValueError('Stock OS outside boot partition changed')
    # Stock SSH/login/network/cloud-init behavior is otherwise unchanged.
    for name in ('cmdline.txt','config.txt','user-data','network-config'):
        def read(image):return subprocess.run([mtype,'-i',str(image)+'@@'+str(start),'::'+name],capture_output=True)
        original=read(base);updated=read(output)
        if (original.returncode,original.stdout)!=(updated.returncode,updated.stdout):raise ValueError('Stock provisioning changed: '+name)
    return {'baseSHA256':expected,'imageSHA256':digest_region(output,0,size),'bytes':size,'rootAndOriginalBootSettingsUnchanged':True,'cardFiles':{n:hashlib.sha256(d).hexdigest() for n,d in files.items()},'physicalBootTested':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--base-sha256',required=True);p.add_argument('--kit',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
    receipt=build(a.base,a.base_sha256,a.kit,a.output)
    a.output.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))

if __name__=='__main__':main()
