"""Clean-image provisioning policy, entirely in temporary files; no live Pi writes."""
import importlib.util,json,sys,tempfile,unittest,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pi'))
spec=importlib.util.spec_from_file_location('distribution_firstboot',root/'pi/distribution/firstboot.py');setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)
class DistributionSetupTests(unittest.TestCase):
 def tree(self,d):
  r=Path(d)
  for p,text in {'etc/pedalbridge-distribution-image':'1\n','etc/passwd':'player:x:1000:1000::/home/player:/bin/bash\n','usr/share/zoneinfo/iso3166.tab':'US\tUnited States\nCA\tCanada\n'}.items():
   f=r/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
  return r
 def test_unique_credentials_generated_locally_and_retry_preserves_them(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d);p=setup.prepare(r,'player','US');before=p.read_bytes();self.assertEqual(p.stat().st_mode&0o777,0o600)
   setup.prepare(r,'player','US');self.assertEqual(p.read_bytes(),before)
   self.assertNotIn('wifiPassword',(r/'etc/pedalbridge/setup-complete.json').read_text())
   self.assertFalse((r/'var/lib/pedalbridge-image-ready').exists()) # only after actual service commands succeed
 def test_unconfigured_account_or_country_writes_nothing(self):
  for admin,country in [('root','US'),('missing','US'),('player','00'),('player','US\nexec')]:
   with tempfile.TemporaryDirectory() as d:
    r=self.tree(d)
    with self.assertRaises(ValueError):setup.prepare(r,admin,country)
    self.assertFalse((r/'etc/NetworkManager').exists())
 def test_stock_disabled_placeholder_is_not_an_owner_login(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d);(r/'etc/passwd').write_text('pi:x:1000:1000::/home/pi:/usr/sbin/nologin\n')
   with self.assertRaisesRegex(ValueError,'Imager'):setup.prepare(r,'pi','US')
 def test_imager_home_is_copied_not_modified_or_logged(self):
  calls=[];identifier='c8c71a11-9fc5-441c-8744-01be31f8af51'
  def run(args,**kw):
   calls.append(args)
   if args[1:3]==['-g','connection.id']:return subprocess.CompletedProcess(args,10,stdout='')
   if args[1:3]==['-g','GENERAL.CON-UUID']:return subprocess.CompletedProcess(args,0,stdout=identifier)
   if args[1:3]==['-g','802-11-wireless.mode']:return subprocess.CompletedProcess(args,0,stdout='infrastructure')
   return subprocess.CompletedProcess(args,0,stdout='')
  self.assertTrue(setup.retain_imager_home(run))
  self.assertIn(['nmcli','connection','clone','uuid',identifier,'pedalbridge-client'],calls)
  modifications=[c for c in calls if c[:3]==['nmcli','connection','modify']]
  self.assertEqual(len(modifications),1);self.assertEqual(modifications[0][3],'pedalbridge-client')
 def test_no_active_home_does_not_guess_a_profile(self):
  calls=[]
  def run(args,**kw):calls.append(args);return subprocess.CompletedProcess(args,10,stdout='')
  self.assertFalse(setup.retain_imager_home(run));self.assertFalse(any(c[1:3]==['connection','clone'] for c in calls))
 def test_stock_firstboot_generates_unique_host_keys(self):
  s=(root/'pi/distribution/install-root.sh').read_text()
  self.assertIn("printf 'uninitialized\\n' > /etc/machine-id",s)
  self.assertNotIn('truncate -s 0 /etc/machine-id',s)
  self.assertIn('00-pedalbridge.preset',s)
  self.assertIn('disable cockpit.socket',s)
  self.assertIn('enable pedalbridge.service',s)
 def test_firstboot_does_not_cycle_with_cloud_final(self):
  # cloud-final is ordered AFTER multi-user.target by stock Raspberry Pi OS.
  # Our multi-user services must finish before that target can be reached.
  unit=(root/'pi/distribution/pedalbridge-image-firstboot.service').read_text()
  self.assertIn('cloud-config.service',unit)
  self.assertNotIn('cloud-final.service',unit)
 def test_owner_image_is_not_a_distribution_input(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaisesRegex(ValueError,'distribution image'):setup.prepare(d,'player','US')
 def test_no_owner_login_cloud_disable_or_root_growth_in_installer(self):
  s=(root/'pi/distribution/install-root.sh').read_text();self.assertIn("shadow.get('pi','')",s);self.assertIn('resize_rootfs: false',s);self.assertIn('NetworkingEnabled=true',s);self.assertIn('WirelessEnabled=true',s)
  for forbidden in ['chpasswd','authorized_keys','cloud-init.disabled','useradd --create-home','auth.json']:self.assertNotIn(forbidden,s)
if __name__=='__main__':unittest.main()

class ImagerSetupTests(unittest.TestCase):
 tree=DistributionSetupTests.tree
 def test_imager_country_and_login_need_no_extra_setup_file(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d);p=r/'boot/firmware/cmdline.txt';p.parent.mkdir(parents=True);p.write_text('root=PARTUUID=test cfg80211.ieee80211_regdom=CA quiet\n')
   live=r/'proc/cmdline';live.parent.mkdir();live.write_text('root=test cfg80211.ieee80211_regdom=US\n')
   self.assertEqual(setup.imager_setup(r),{'schema':1,'admin':'player','country':'CA'})
   self.assertFalse((r/'etc/NetworkManager').exists())
 def test_wifi_country_is_read_without_copying_home_credentials(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d);p=r/'boot/firmware/network-config';p.parent.mkdir(parents=True);p.write_text('network:\n  version: 2\n  wifis:\n    wlan0:\n      regulatory-domain: US\n      access-points:\n        Example:\n          password: sample-test-only\n')
   value=setup.imager_setup(r);self.assertEqual(value,{'schema':1,'admin':'player','country':'US'});self.assertNotIn('sample-test-only',json.dumps(value))
 def test_missing_country_and_ambiguous_logins_fail_without_changes(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d)
   with self.assertRaisesRegex(ValueError,'country'):setup.imager_setup(r)
   with (r/'etc/passwd').open('a') as f:f.write('another:x:1001:1001::/home/another:/bin/bash\n')
   with self.assertRaisesRegex(ValueError,'login'):setup.imager_setup(r)
   self.assertFalse((r/'etc/NetworkManager').exists())
 def test_home_profile_is_retained_when_first_boot_is_away_from_home(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.tree(d);p=r/'boot/firmware/network-config';p.parent.mkdir(parents=True);p.write_text('network:\n  wifis:\n    wlan0:\n      access-points:\n        Chosen network: {}\n')
   identifier='c8c71a11-9fc5-441c-8744-01be31f8af51';calls=[]
   def run(args,**kw):
    calls.append(args);key=args[2] if len(args)>2 else ''
    answers={'connection.id':'','GENERAL.CON-UUID':'','UUID':identifier,'connection.type':'802-11-wireless','connection.interface-name':'wlan0','802-11-wireless.mode':'infrastructure','802-11-wireless.ssid':'Chosen network'}
    return subprocess.CompletedProcess(args,0,stdout=answers.get(key,''))
   self.assertTrue(setup.retain_imager_home(run,r))
   self.assertIn(['nmcli','connection','clone','uuid',identifier,'pedalbridge-client'],calls)
   self.assertFalse(any('Chosen network' in arg for command in calls for arg in command))
