"""Synthetic appliance configuration tests; no network/service/hardware actions."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('pi_admin',Path(__file__).resolve().parents[1]/'pi/admin.py');admin=importlib.util.module_from_spec(spec);spec.loader.exec_module(admin)
class ApplianceConfig(unittest.TestCase):
 def test_valid_stadium_routes(self):
  for host in ('','stadium.local','192.0.2.8','fe80::1%usb0'):
   self.assertEqual(admin.config(dict(host=host,port=2001,route='automatic'))['host'],host)
 def test_rejects_command_and_keyfile_injection(self):
  for host in ('-x','a;reboot','$(id)','a\nb','a b','fe80::1%eth0;id'):
   with self.assertRaises(ValueError):admin.config(dict(host=host,port=2001,route='usb'))
  for body in (dict(host='',port=True,route='usb'),dict(host='',port=0,route='usb'),dict(host='',port=2001,route='shell'),dict(host='',port=2001,route='usb',command='reboot')):
   with self.assertRaises(ValueError):admin.config(body)
 def test_wifi_rejects_multiline_values_before_running_anything(self):
  with patch.object(admin,'call') as call:
   for ssid,password in [('x\n[ipv4]','abcdefgh'),('test','abc\ndefgh'),('test','short'),('x'*33,'abcdefgh')]:
    with self.assertRaises(ValueError):admin.wifi(dict(ssid=ssid,password=password))
   call.assert_not_called()
 def test_atomic_config_preserves_service_read_access(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'config.json';p.write_text('{}');p.chmod(0o640)
   admin.write_private(p,'{"host":""}')
   self.assertEqual(p.stat().st_mode&0o777,0o640);self.assertEqual(json.loads(p.read_text()),{'host':''})
 def test_only_fixed_service_operations(self):
  with patch.object(admin.os,'geteuid',return_value=0),patch.object(admin,'call') as call:
   admin.main('restart');call.assert_called_once_with(['systemctl','restart','pedalbridge.service'])
   with self.assertRaises(ValueError):admin.main('restart;reboot')

class LinuxQCIdentity(unittest.TestCase):
 def test_raw_midi_must_share_selected_hid_usb_parent(self):
  from pedalbridge.linux_qc_midi import endpoint
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);usb=r/'devices/usb1/1-2';usb.mkdir(parents=True);(usb/'idVendor').write_text('152a');(usb/'idProduct').write_text('880a')
   hid=r/'class/hidraw/hidraw3';hid.mkdir(parents=True);(hid/'device').symlink_to(usb)
   midi=r/'class/sound/midiC2D0';midi.mkdir(parents=True);(midi/'device').symlink_to(usb)
   self.assertEqual(endpoint(dict(path=b'/dev/hidraw3'),r),'midiC2D0')
   other=r/'class/sound/midiC2D1';other.mkdir();(other/'device').symlink_to(usb)
   with self.assertRaises(RuntimeError):endpoint(dict(path=b'/dev/hidraw3'),r)
 def test_no_generic_midi_input(self):
  from pedalbridge.linux_qc_midi import send
  for args in [('note',1,1),('tap',0,1),('tap',1,128)]:
   with self.assertRaises(ValueError):send({},*args)

class DiscoveryAddresses(unittest.TestCase):
 def test_linux_uses_real_addresses_not_debian_loopback_hostname(self):
  from pedalbridge.discovery import advertised_addresses
  rows=[{'addr_info':[{'family':'inet','local':'127.0.0.1'},{'family':'inet','local':'10.77.0.1'},{'family':'inet','local':'192.0.2.9'},{'family':'inet6','local':'fe80::1'}]}]
  with patch('pedalbridge.discovery.platform.system',return_value='Linux'),patch('pedalbridge.discovery.subprocess.check_output',return_value=json.dumps(rows).encode()):
   self.assertEqual(advertised_addresses(),[bytes([10,77,0,1]),bytes([192,0,2,9])])
class ScopedUSBRoutes(unittest.TestCase):
 def test_linux_link_local_uses_explicit_usb_scope(self):
  from pedalbridge.discovery import route_interface
  with patch('pedalbridge.discovery.platform.system',return_value='Linux'),patch('pedalbridge.discovery.socket.if_nametoindex',return_value=4),patch('pedalbridge.discovery.subprocess.check_output',return_value='[{"dev":"usb0"}]') as command:
   self.assertEqual(route_interface('fe80::1%usb0'),'usb0')
   self.assertEqual(command.call_args.args[0],['ip','-j','-6','route','get','fe80::1','oif','usb0'])
if __name__=='__main__':unittest.main()

class BlankApplianceStatusTests(unittest.TestCase):
 def test_status_without_hotspot_profile(self):
  import tempfile,io,json
  from contextlib import redirect_stdout
  from types import SimpleNamespace
  with tempfile.TemporaryDirectory() as d,patch.object(admin.os,'geteuid',return_value=0),patch.object(admin,'AP',Path(d)/'absent'),patch.object(admin,'STATE',Path(d)/'state'),patch.object(admin.subprocess,'run',return_value=SimpleNamespace(stdout='active\n')):
   output=io.StringIO()
   with redirect_stdout(output):admin.main('status')
   self.assertEqual(json.loads(output.getvalue())['apName'],'')
