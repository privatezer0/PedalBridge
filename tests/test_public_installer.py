"""Public installer must not provision owner accounts, secrets or disk images."""
from pathlib import Path
import subprocess,unittest
class PublicInstallerTests(unittest.TestCase):
 def test_shell_syntax_and_local_generation_boundary(self):
  root=Path(__file__).resolve().parents[1];script=root/'pi/install.sh'
  subprocess.run(['bash','-n',str(script)],check=True)
  text=script.read_text();self.assertIn('secrets.token_urlsafe',text);self.assertIn('if [[ ! -f /etc/NetworkManager',text);self.assertIn('Existing SSH/login/Wi-Fi settings preserved',text)
  for forbidden in ['dd if=','mkfs','useradd jason','auth.json','/Users/','sudo reboot','nmcli connection up pedalbridge-ap']:self.assertNotIn(forbidden,text)
 def test_source_packager_uses_tracked_allowlist(self):
  text=(Path(__file__).resolve().parents[1]/'scripts/package_installers.py').read_text();self.assertIn("'ls-files'",text);self.assertIn('SOURCE-SHA256.json',text);self.assertIn('forbidden.intersection',text)
if __name__=='__main__':unittest.main()
