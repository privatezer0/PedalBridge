import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('tablet_settings',Path(__file__).parents[1]/'pi/tablet_settings.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class TabletNetworkSettings(unittest.TestCase):
    def test_wifi_password_stays_out_of_process_arguments_and_profile_is_private(self):
        with tempfile.TemporaryDirectory() as folder:
            profile=Path(folder)/'client';calls=[]
            def run(args,timeout=10):calls.append(args);return ''
            with patch.object(module,'PROFILE',profile),patch.object(module,'run',side_effect=run),patch.object(module,'state',return_value={'connected':True}):
                module.connect({'ssid':'A network','password':'quietsecret'})
            self.assertNotIn('quietsecret',repr(calls));self.assertEqual(profile.stat().st_mode&0o777,0o600)
            self.assertIn('ssid=65;32;110;101;116;119;111;114;107;',profile.read_text())
    def test_failed_join_restores_previous_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile=Path(folder)/'client';profile.write_bytes(b'original private profile')
            def run(args,timeout=10):
                if args[:3]==['nmcli','--wait','25']:raise RuntimeError('activation failed')
                return ''
            with patch.object(module,'PROFILE',profile),patch.object(module,'run',side_effect=run):
                with self.assertRaises(RuntimeError):module.connect({'ssid':'Other network','password':'quietsecret'})
            self.assertEqual(profile.read_bytes(),b'original private profile')
    def test_invalid_ssid_and_password_cannot_reach_nmcli(self):
        with patch.object(module,'run') as run:
            for request in [{'ssid':'x'*33,'password':'quietsecret'},{'ssid':'test','password':'bad\nsecret'},{'ssid':'test','password':'short'}]:
                with self.assertRaises(ValueError):module.connect(request)
            run.assert_not_called()
