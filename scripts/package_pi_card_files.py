"""Small public FAT-partition kit: no OS accounts, networks or boot installer."""
import argparse,hashlib,json,pathlib,subprocess,sys,zipfile
root=pathlib.Path(__file__).resolve().parents[1]
NAMES={'ssh','SETUP-PEDALBRIDGE.sh','PedalBridge-Pi-Setup.zip','PEDALBRIDGE-READ-ME.txt'}

def validate(path):
    with zipfile.ZipFile(path) as kit:
        if set(kit.namelist())!=NAMES or len(kit.namelist())!=len(NAMES) or kit.testzip():raise ValueError('Unexpected card kit contents')
        if kit.read('ssh')!=b'':raise ValueError('SSH marker must be empty')
        return {name:kit.read(name) for name in sorted(NAMES)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=pathlib.Path,required=True);a=p.parse_args();a.output_dir.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(root/'scripts/package_pi_setup.py'),'--output-dir',str(a.output_dir)],check=True)
    target=a.output_dir/'PedalBridge-Pi-Stock-Card-Files.zip'
    values={'ssh':b'','SETUP-PEDALBRIDGE.sh':(root/'pi/card-setup.sh').read_bytes(),'PedalBridge-Pi-Setup.zip':(a.output_dir/'PedalBridge-Pi-Setup.zip').read_bytes(),'PEDALBRIDGE-READ-ME.txt':(root/'pi/CARD-READ-ME.txt').read_bytes()}
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as kit:
        for name,data in sorted(values.items()):kit.writestr(name,data)
    assert validate(target)==values
    receipt={name:hashlib.sha256(data).hexdigest() for name,data in values.items()}
    (a.output_dir/'card-files-sha256.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('Generic card kit verified:',target.name,hashlib.sha256(target.read_bytes()).hexdigest())

if __name__=='__main__':main()
