#!/usr/bin/python3
"""Fixed privileged operations for the authenticated local Cockpit dashboard."""
import ipaddress,json,os,re,subprocess,sys,tempfile
from pathlib import Path
CONFIG=Path('/etc/pedalbridge/config.json');STATE=Path('/var/lib/pedalbridge/status.json');AP=Path('/etc/pedalbridge/ap.json')
def call(args,timeout=20):return subprocess.run(args,check=True,capture_output=True,text=True,timeout=timeout,cwd='/opt/pedalbridge/source').stdout
def read_body():
 raw=sys.stdin.buffer.read(4097)
 if len(raw)>4096:raise ValueError('Request too large')
 b=json.loads(raw)
 if not isinstance(b,dict):raise ValueError('Invalid request')
 return b
def config(b):
 if set(b)!={'host','port','route'}:raise ValueError('Invalid configuration fields')
 host=b['host']
 if not isinstance(host,str) or len(host)>253 or host.startswith('-') or any(c.isspace() for c in host):raise ValueError('Invalid Stadium address')
 if host:
  try:ipaddress.ip_address(host.split('%')[0])
  except ValueError:
   if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',host):raise ValueError('Enter a hostname or IP address')
  if '%' in host and not re.fullmatch(r'[\w.:-]+%[A-Za-z0-9_.-]+',host):raise ValueError('Invalid interface scope')
 if type(b['port']) is not int or not 1<=b['port']<=65534 or b['route'] not in ('automatic','usb','wifi'):raise ValueError('Invalid route or port')
 return b
def write_private(path,data):
 fd,tmp=tempfile.mkstemp(dir=path.parent)
 try:
  current=path.stat() if path.exists() else None
  os.fchmod(fd,current.st_mode & 0o777 if current else 0o600)
  if current:os.fchown(fd,current.st_uid,current.st_gid)
  with os.fdopen(fd,'w') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def wifi(b):
 if set(b)!={'ssid','password'} or not all(isinstance(b[k],str) for k in b):raise ValueError('Invalid Wi-Fi settings')
 ssid,password=b['ssid'],b['password']
 if not 1<=len(ssid.encode())<=32 or not 8<=len(password)<=63 or any(ord(c)<32 or c in '\\' for c in ssid+password):raise ValueError('Use a network name and an 8–63 character password without control characters or backslashes')
 # Values never enter shell or process arguments; keyfile is root-only.
 path=Path('/etc/NetworkManager/system-connections/pedalbridge-client.nmconnection')
 write_private(path,f'[connection]\nid=pedalbridge-client\ntype=wifi\ninterface-name=wlan0\nautoconnect=true\nautoconnect-priority=200\nautoconnect-retries=1\n\n[wifi]\nmode=infrastructure\npowersave=2\nssid={ssid}\n\n[wifi-security]\nkey-mgmt=wpa-psk\npsk={password}\n\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n')
 call(['nmcli','connection','load',str(path)])
 call(['nmcli','connection','modify','pedalbridge-ap','connection.autoconnect','yes'])
 # systemd detaches activation so losing the browser link cannot abort it.
 call(['systemd-run','--unit=pedalbridge-network-switch','--collect','--','/usr/local/sbin/pedalbridge-network-switch','wifi'])
def main(action):
 if os.geteuid()!=0:raise ValueError('Administrator access required')
 if action in ('start','stop','restart'):call(['systemctl',action,'pedalbridge.service'])
 elif action=='configuration':print(CONFIG.read_text())
 elif action=='configure':
  b=config(read_body());write_private(CONFIG,json.dumps(b)+'\n');call(['systemctl','restart','pedalbridge.service'])
 elif action=='status':
  state={}
  if STATE.is_file():
   try:state=json.loads(STATE.read_text())
   except ValueError:pass
  result=subprocess.run(['systemctl','is-active','pedalbridge.service'],capture_output=True,text=True)
  print(json.dumps(dict(service=result.stdout.strip(),bridge=state,apName=json.loads(AP.read_text()).get('ssid','') if AP.is_file() else '')))
 elif action=='discover':print(call(['/opt/pedalbridge/venv/bin/python','-m','pedalbridge','--discover']))
 elif action=='logs':print(call(['journalctl','-u','pedalbridge.service','-n','60','--no-pager','-o','cat']))
 elif action=='hotspot':
  call(['nmcli','connection','modify','pedalbridge-ap','connection.autoconnect','yes'])
  call(['systemd-run','--unit=pedalbridge-network-switch','--collect','--','/usr/local/sbin/pedalbridge-network-switch','hotspot'])
 elif action=='wifi':wifi(read_body())
 else:raise ValueError('Unsupported operation')
if __name__=='__main__':
 try:
  if len(sys.argv)!=2:raise ValueError('Choose one operation')
  main(sys.argv[1])
 except Exception:
  print('PedalBridge operation failed. Check configuration or service logs; no operation was retried.',file=sys.stderr);sys.exit(1)
