"""Guided setup keeps credentials out of commands and preserves existing access."""
import argparse,importlib.util,pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pi_setup',root/'pi/setup.py');setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)

class GuidedSetupTests(unittest.TestCase):
 def test_name_validation_rejects_shell_input_and_invalid_hostnames(self):
  self.assertEqual(setup.valid_name(' Studio-Rig '),'studio-rig')
  for name in ('','-bad','bad-','two words','x;reboot','a'*64):
   with self.assertRaises(ValueError):setup.valid_name(name)
 def test_prompt_uses_saved_wifi_without_requesting_its_password(self):
  args=argparse.Namespace(name='pedalbridge',country='US',non_interactive=False)
  answers=iter(['studio-rig','',''])
  with patch.object(setup,'valid_country',return_value='US'):
   result=setup.choices(args,('uuid','Existing home'),read=lambda _:next(answers),secret=lambda _:self.fail('Existing Wi-Fi password must not be requested'))
  self.assertEqual(result,('studio-rig','US',None))
 def test_new_wifi_password_goes_only_to_protected_profile_writer(self):
  calls=[];requests=[]
  setup.join_wifi('Chosen home','test-only-secret',None,run=lambda args,**kw:calls.append(args),connect=lambda request:requests.append(request))
  self.assertEqual(requests,[{'ssid':'Chosen home','password':'test-only-secret'}])
  self.assertNotIn('test-only-secret',str(calls));self.assertNotIn('Chosen home',str(calls))
 def test_failed_join_restores_original_network_uuid_and_hides_errors(self):
  calls=[]
  def fail(_):raise RuntimeError('private contents must not escape')
  with self.assertRaisesRegex(RuntimeError,'Check the name and password') as error:
   setup.join_wifi('Chosen home','test-only-secret',('original-uuid','Old home'),run=lambda args,**kw:calls.append(args),connect=fail)
  self.assertNotIn('private contents',str(error.exception))
  self.assertIn(['nmcli','--wait','20','connection','up','uuid','original-uuid'],calls)
 def test_remember_clones_by_uuid_without_changing_original(self):
  calls=[]
  def run(args,**kw):calls.append(args);return ''
  self.assertTrue(setup.remember_wifi(('chosen-uuid','Home'),run))
  self.assertIn(['nmcli','connection','clone','uuid','chosen-uuid','pedalbridge-client'],calls)
  self.assertTrue(all(c[3]=='pedalbridge-client' for c in calls if c[:3]==['nmcli','connection','modify']))
 def test_existing_bridge_network_is_not_replaced_on_rerun(self):
  calls=[]
  def run(args,**kw):calls.append(args);return 'pedalbridge-client'
  setup.remember_wifi(('uuid','Home'),run)
  self.assertFalse(any(c[1:3]==['connection','clone'] for c in calls))
 def test_rename_preserves_localhost_other_aliases_and_backup(self):
  with tempfile.TemporaryDirectory() as d:
   r=pathlib.Path(d);(r/'etc').mkdir();(r/'etc/hostname').write_text('old\n');(r/'etc/hosts').write_text('127.0.0.1 localhost\n127.0.1.1 old retained # comment\n::1 localhost\n')
   template=r/'etc/cloud/templates/hosts.debian.tmpl';template.parent.mkdir(parents=True);template.write_text('## template:jinja\n127.0.1.1 {{fqdn}} {{ hostname }} retained\n127.0.0.1 localhost\n')
   calls=[]
   with patch.object(setup.socket,'gethostname',return_value='old'):
    setup.rename('studio-rig',root=r,run=lambda args:calls.append(args))
   self.assertEqual(calls,[['hostnamectl','set-hostname','studio-rig']])
   self.assertEqual((r/'etc/hosts').read_text(),'127.0.0.1 localhost\n127.0.1.1\tstudio-rig retained # comment\n::1 localhost\n')
   self.assertTrue(list((r/'var/backups/pedalbridge-setup').glob('*/hosts')))
   self.assertEqual(template.read_text(),'## template:jinja\n127.0.1.1\tstudio-rig retained\n127.0.0.1 localhost\n')
 def test_shell_entry_point_is_valid_and_keeps_existing_pi_installer(self):
  subprocess.run(['bash','-n',str(root/'install.sh')],check=True)
  source=(root/'pi/setup.py').read_text()
  self.assertIn("with_name('install.sh')",source)
  for value in ('mkfs','dd if=','chpasswd','authorized_keys.write','ssh_host_'):self.assertNotIn(value,source)
