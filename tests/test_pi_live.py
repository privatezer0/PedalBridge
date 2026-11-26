"""Live setup must preserve the owner's working operating system and settings."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('live_config', Path(__file__).parents[1]/'pi/live_config.py')
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


class LiveConfiguration(unittest.TestCase):
    def test_existing_os_identity_login_and_bridge_settings_survive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = {'etc/machine-id': 'existing-id', 'etc/hostname': 'OwnerPi',
                        'etc/ssh/sshd_config': 'existing SSH configuration',
                        'home/jason/.ssh/authorized_keys': 'existing-key',
                        'etc/pedalbridge/config.json': json.dumps(dict(host='192.0.2.10', port=2001, route='wifi'))}
            for name, text in original.items():
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            live.configure(root, 'jason', dict(ssid='Test AP', wifiPassword='test-passphrase'))
            for name, text in original.items():
                self.assertEqual((root/name).read_text(), text)
            self.assertFalse((root/'etc/cloud/cloud-init.disabled').exists())
            profile = root/'etc/NetworkManager/system-connections/pedalbridge-ap.nmconnection'
            self.assertEqual(profile.stat().st_mode & 0o777, 0o600)
            self.assertIn('mode=ap\n', profile.read_text())
            self.assertIn('method=shared\n', profile.read_text())
            self.assertNotIn('test-passphrase', (root/'etc/pedalbridge/ap.json').read_text())

    def test_invalid_input_cannot_write_profiles_or_inject_sudo_commands(self):
        for admin, password in [('jason\nroot', 'test-passphrase'), ('jason', 'pass\n[ipv4]')]:
            with tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(ValueError):
                    live.configure(temporary, admin, dict(ssid='Test AP', wifiPassword=password))
                self.assertEqual(list(Path(temporary).iterdir()), [])
