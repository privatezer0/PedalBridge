"""Distribution card contents must not provision the builder's personal state."""
import importlib.util,pathlib,sys,tempfile,unittest,zipfile
from unittest.mock import patch
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from package_pi_card_files import validate,NAMES
from build_stock_pi_card import build

class StockCardTests(unittest.TestCase):
 def test_card_kit_requires_exact_four_public_files_and_empty_ssh_marker(self):
  with tempfile.TemporaryDirectory() as directory:
   path=pathlib.Path(directory)/'kit.zip'
   with zipfile.ZipFile(path,'w') as z:
    for name in NAMES:z.writestr(name,b'' if name=='ssh' else b'public test content')
   self.assertEqual(set(validate(path)),NAMES)
   with zipfile.ZipFile(path,'a') as z:z.writestr('user-data','do not distribute')
   with self.assertRaises(ValueError):validate(path)
 def test_user_run_wrapper_inherits_the_pi_login_and_prompts_normally(self):
  text=(root/'pi/card-setup.sh').read_text()
  import subprocess
  subprocess.run(['bash','-n',str(root/'pi/card-setup.sh')],check=True)
  self.assertIn('sudo bash',text);self.assertIn('PedalBridge/install.sh',text)
  for forbidden in ('--non-interactive','--name','--keep-wifi','runcmd','authorized_keys','chpasswd','jason','pedalbridge-test'):self.assertNotIn(forbidden,text)
 def test_builder_refuses_wrong_base_before_creating_image(self):
  with tempfile.TemporaryDirectory() as directory:
   base=pathlib.Path(directory)/'base.img';base.write_bytes(b'not official')
   output=base.with_name('candidate.img')
   with self.assertRaisesRegex(ValueError,'checksum'):build(base,'0'*64,base,output)
   self.assertFalse(output.exists())
 def test_builder_never_overwrites_an_existing_file(self):
  with tempfile.TemporaryDirectory() as directory:
   base=pathlib.Path(directory)/'base.img';base.write_bytes(b'unchanged')
   with self.assertRaises(ValueError):build(base,'0'*64,base,base)
   self.assertEqual(base.read_bytes(),b'unchanged')
 def test_prompt_with_no_network_asks_user_for_wifi_and_hidden_password(self):
  spec=importlib.util.spec_from_file_location('card_guided_setup',root/'pi/setup.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  import argparse
  answers=iter(['travel-rig','US','My chosen Wi-Fi']);secret=[]
  with patch.object(module,'valid_country',return_value='US'):
   result=module.choices(argparse.Namespace(name=None,country=None,non_interactive=False),None,read=lambda _:next(answers),secret=lambda prompt:secret.append(prompt) or 'example-only-password')
  self.assertEqual(result,('travel-rig','US',('My chosen Wi-Fi','example-only-password')));self.assertEqual(len(secret),1)
