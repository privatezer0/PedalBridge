import asyncio,importlib.util,json,pathlib,sys,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pi'))
import appliance_account
from pedalbridge.helper_name import get_name,set_name,validate_name

class ApplianceSetupTests(unittest.TestCase):
 def blank(self,directory):
  r=pathlib.Path(directory);(r/'etc').mkdir();(r/'etc/pedalbridge-appliance-image').touch();(r/'etc/passwd').write_text('root:x:0:0:root:/root:/bin/bash\npi:x:1000:1000::/home/pi:/usr/sbin/nologin\n');return r
 def test_name_is_persistent_without_changing_os_hostname_or_identity(self):
  with tempfile.TemporaryDirectory() as d:
   identity=SimpleNamespace(directory=pathlib.Path(d),pin='f'*64)
   set_name(identity,'My travel rig');self.assertEqual(get_name(identity),'My travel rig')
   self.assertEqual(identity.pin,'f'*64);self.assertEqual(list(pathlib.Path(d).iterdir()),[pathlib.Path(d)/'helper-name.json'])
 def test_invalid_names_are_rejected_before_persistence(self):
  for value in ('','x'*41,'name\nline','nul\0',None):
   with self.assertRaises(ValueError):validate_name(value)
 def test_advertised_name_keeps_android_reconnect_suffix(self):
  from pedalbridge.bluetooth import advertising_name,metadata
  self.assertLessEqual(len(metadata(129,'a'*64,'🎸'*40)),512)
  for name in ['Studio rig','A'*40,'🎸'*40]:
   result=advertising_name(name,'abcd'+'0'*60)
   self.assertTrue(result.endswith(' abcd'));self.assertLessEqual(len(result.encode()),23)
 def test_ssh_setup_never_replaces_existing_owner_account(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.blank(d);(r/'etc/passwd').write_text((r/'etc/passwd').read_text()+'existing:x:1001:1001::/home/existing:/bin/bash\n')
   with patch.object(appliance_account.subprocess,'run') as run:
    with self.assertRaises(ValueError):appliance_account.configure('owner','example-test-password',r,run)
    run.assert_not_called()
 def test_ssh_password_uses_stdin_and_is_never_saved(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.blank(d);calls=[]
   def run(args,**kw):calls.append((args,kw));return SimpleNamespace(returncode=0)
   banner=r/'etc/ssh/sshd_config.d/rename_user.conf';banner.parent.mkdir(parents=True);banner.write_text('Banner /usr/share/userconf-pi/sshd_banner\n')
   result=appliance_account.configure('owner','example-test-password',r,run)
   self.assertFalse(banner.exists())
   self.assertTrue(result['sshConfigured']);self.assertNotIn('example-test-password',json.dumps(result))
   self.assertEqual(calls[1][0],['chpasswd']);self.assertEqual(calls[1][1]['input'],'owner:example-test-password\n')
   self.assertNotIn('example-test-password',str([c[0] for c in calls]))
   self.assertNotIn('example-test-password',(r/'var/lib/pedalbridge/ssh-owner.json').read_text())
   self.assertFalse(appliance_account.available(r))
 def test_normal_pi_is_not_a_factory_image_and_will_not_create_accounts(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertFalse(appliance_account.available(pathlib.Path(d)))
 def test_image_startup_does_not_require_imager_account_or_wifi(self):
  text=(root/'pi/appliance/install-root.sh').read_text()
  self.assertNotIn('pedalbridge-image-firstboot.service',text)
  self.assertNotIn('prepare_country.py',text)
  self.assertIn('systemctl mask userconfig.service',text)
  self.assertIn('touch /etc/cloud/cloud-init.disabled',text)
  self.assertIn('avahi-daemon bluetooth ssh pedalbridge.service',text)
  self.assertIn('ssh-keygen -A',text)
  self.assertNotIn('chpasswd',text)
  import subprocess
  for name in ['build-image.sh','install-root.sh']:subprocess.run(['bash','-n',str(root/'pi/appliance'/name)],check=True)

class ApplianceWireTests(unittest.IsolatedAsyncioTestCase):
 async def test_rename_request_only_changes_helper_name_and_restarts_after_reply(self):
  import ssl
  from pedalbridge.security import Identity
  from pedalbridge.server import Bridge,Target
  with tempfile.TemporaryDirectory() as d:
   identity=Identity(d);bridge=Bridge(identity,Target(None),local_pairing=True)
   port=await bridge.start('127.0.0.1',0);restarted=[]
   async def restart():restarted.append(True)
   bridge.restart=restart
   tls=ssl.create_default_context(cafile=str(pathlib.Path(d)/'identity.pem'));tls.check_hostname=False
   try:
    with patch('pedalbridge.server.platform.system',return_value='Linux'):
     r,w=await asyncio.open_connection('127.0.0.1',port,ssl=tls)
     w.write(json.dumps({'protocol':1,'token':identity.token,'channel':'settings','action':'rename','name':'Travel rig'}).encode()+b'\n');await w.drain()
     reply=json.loads(await asyncio.wait_for(r.readline(),3));self.assertTrue(reply['ok']);self.assertEqual(reply['name'],'Travel rig')
     w.close();await w.wait_closed();await asyncio.sleep(.01)
    self.assertEqual(get_name(identity),'Travel rig');self.assertEqual(restarted,[True])
   finally:await bridge.stop()
