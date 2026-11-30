"""Country setup preserves network seed bytes and cannot wait on PID 1."""
import importlib.util,sys,tempfile,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pi'))
spec=importlib.util.spec_from_file_location('distribution_country',root/'pi/distribution/prepare_country.py')
country=importlib.util.module_from_spec(spec);spec.loader.exec_module(country)

class CountrySetupTests(unittest.TestCase):
 def tree(self,d,text):
  r=Path(d)
  for name,value in {'etc/pedalbridge-distribution-image':'1','usr/share/zoneinfo/iso3166.tab':'US\tUnited States\nCA\tCanada\n','boot/firmware/cmdline.txt':'console=serial0,115200 root=PARTUUID=test quiet\n','boot/firmware/network-config':text}.items():
   p=r/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
  return r
 def test_only_country_line_changes_and_retry_is_a_noop(self):
  for value in ('US','"US"',"'US'"):
   line='      regulatory-domain: '+value+' # Imager choice\n'
   seed='network:\n  version: 2\n  wifis:\n    wlan0:\n'+line+'      access-points:\n        "Chosen network":\n          password: "complex:# test value"\n'
   if value=='"US"':seed=seed.replace('\n','\r\n');line=line.replace('\n','\r\n')
   with tempfile.TemporaryDirectory() as d:
    r=self.tree(d,seed);self.assertEqual(country.prepare(r),'US')
    self.assertEqual((r/'boot/firmware/network-config').read_bytes(),seed.replace(line,'').encode())
    self.assertIn('cfg80211.ieee80211_regdom=US',(r/'boot/firmware/cmdline.txt').read_text())
    files={str(p):p.read_bytes() for p in r.rglob('*') if p.is_file()}
    self.assertIsNone(country.prepare(r));self.assertEqual(files,{str(p):p.read_bytes() for p in r.rglob('*') if p.is_file()})
 def test_invalid_or_conflicting_country_never_partially_changes_seed(self):
  for value in ('XX','[US]','US\n    wlan1:\n      regulatory-domain: CA'):
   seed='wifis:\n    wlan0:\n      regulatory-domain: '+value+'\n'
   with tempfile.TemporaryDirectory() as d:
    r=self.tree(d,seed);before={str(p):p.read_bytes() for p in r.rglob('*') if p.is_file()}
    with self.assertRaises(ValueError):country.prepare(r)
    self.assertEqual(before,{str(p):p.read_bytes() for p in r.rglob('*') if p.is_file()})
 def test_service_runs_before_cloud_init_without_default_basic_target_dependency(self):
  unit=(root/'pi/distribution/pedalbridge-image-country.service').read_text()
  self.assertIn('DefaultDependencies=no',unit);self.assertIn('Before=cloud-init-local.service',unit)
  self.assertIn('RequiredBy=cloud-init-local.service',unit)
  source=(root/'pi/distribution/prepare_country.py').read_text()
  self.assertNotIn("['systemctl'",source);self.assertNotIn("['raspi-config'",source)
