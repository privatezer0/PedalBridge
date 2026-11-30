"""Create Imager metadata from a fully read-back compressed Pi image.

The normal Imager wizard owns usernames, Wi-Fi, country and SSH options.
This catalog contains download metadata only, never provisioning credentials.
"""
import argparse,datetime,hashlib,json,lzma,pathlib

def catalog(image,official,version,url,expected):
 image=pathlib.Path(image)
 if not image.is_file() or not image.name.endswith('.img.xz'):raise ValueError('Choose a compressed image file')
 compressed=hashlib.sha256();raw=hashlib.sha256();size=0
 with image.open('rb') as stream:
  while chunk:=stream.read(1024*1024):compressed.update(chunk)
 with lzma.open(image,'rb') as stream:
  while chunk:=stream.read(1024*1024):raw.update(chunk);size+=len(chunk)
 if size!=8*1024**3 or raw.hexdigest()!=expected:raise ValueError('Decompressed image does not match the verified build')
 return {'imager':official['imager'],'os_list':[dict(name='PedalBridge '+version+' — Raspberry Pi 5',description='QCPad and StadiumPad helper. Choose your Wi-Fi, country and SSH login in the setup wizard.',icon='https://raw.githubusercontent.com/privatezer0/PedalBridge/main/assets/brand/pedalbridge-icon.png',url=url,extract_size=size,extract_sha256=raw.hexdigest(),image_download_size=image.stat().st_size,image_download_sha256=compressed.hexdigest(),release_date=datetime.date.today().isoformat(),init_format='cloudinit-rpi',devices=['pi5-64bit'])]}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=pathlib.Path,required=True);p.add_argument('--official-catalog',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--version',default='0.5.3');p.add_argument('--url',required=True);p.add_argument('--expected-extract-sha256',required=True);a=p.parse_args()
 value=catalog(a.image,json.loads(a.official_catalog.read_text()),a.version,a.url,a.expected_extract_sha256)
 a.output.write_text(json.dumps(value,indent=2)+'\n');print('Imager catalog verified and written. No login or Wi-Fi credentials included.')
if __name__=='__main__':main()
