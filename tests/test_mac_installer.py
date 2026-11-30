"""Distribution gates run before creating a package; no system installer is run."""
import importlib.util,plistlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('package_mac',Path(__file__).resolve().parents[1]/'scripts/package_mac_installer.py')
pkg=importlib.util.module_from_spec(spec);spec.loader.exec_module(pkg)
class MacInstallerTests(unittest.TestCase):
 def app(self,root):
  p=Path(root)/'PedalBridge.app';(p/'Contents').mkdir(parents=True)
  (p/'Contents/Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier':'com.privatezero.pedalbridge'}));return p
 def test_development_signature_rejected_for_distribution(self):
  with tempfile.TemporaryDirectory() as d,patch.object(pkg.subprocess,'run'),patch.object(pkg.subprocess,'check_output',return_value='Authority=Apple Development: local\nflags=0x0'):
   p=self.app(d)
   with self.assertRaisesRegex(ValueError,'Developer ID Application'):pkg.validate_app(p,False)
   pkg.validate_app(p,True)
 def test_private_state_rejected_even_for_preview(self):
  with tempfile.TemporaryDirectory() as d:
   p=self.app(d);(p/'Contents/auth.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'Private runtime'):pkg.validate_app(p,True)
 def test_developer_id_runtime_required(self):
  with tempfile.TemporaryDirectory() as d,patch.object(pkg.subprocess,'run'),patch.object(pkg.subprocess,'check_output',return_value='Authority=Developer ID Application: publisher\nflags=0x10000(runtime)'):
   pkg.validate_app(self.app(d),False)
 def test_nested_native_dependency_cannot_exceed_the_advertised_os(self):
  with tempfile.TemporaryDirectory() as d:
   app=self.app(d);native=app/'Contents/native.so';native.write_bytes(b'\xcf\xfa\xed\xfe'+b'fixture')
   with patch.object(pkg.subprocess,'check_output',return_value='cmd LC_BUILD_VERSION\n minos 26.0\n sdk 26.5'):
    with self.assertRaisesRegex(ValueError,'newer macOS'):pkg.validate_deployment(app,'14.0')
   with patch.object(pkg.subprocess,'check_output',return_value='cmd LC_BUILD_VERSION\n minos 14.0\n sdk 26.5'):
    pkg.validate_deployment(app,'14.0')
if __name__=='__main__':unittest.main()
