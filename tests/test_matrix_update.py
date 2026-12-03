import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('matrix_update',Path(__file__).resolve().parents[1]/'scripts/apply_matrix_update.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class UpdateTests(unittest.TestCase):
 def fixture(self,root):
  package=root/'package';source=root/'source';manifest={}
  for name in ['pedalbridge/__init__.py','pedalbridge/server.py','pedalbridge/midi.py']:
   target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text('version=1\n')
   payload=package/name;payload.parent.mkdir(parents=True,exist_ok=True);payload.write_text('version=2\n')
   manifest[name]={'before':module.digest(target.read_bytes()),'after':module.digest(payload.read_bytes())}
  (package/'matrix-update.json').write_text(json.dumps(manifest));return package,source
 def test_applies_only_expected_files_and_rolls_back_failed_restart(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);package,source=self.fixture(root)
   with patch.object(module.os,'chown'),patch.object(module.subprocess,'run',side_effect=[RuntimeError('fixture restart failure'),None]):
    with self.assertRaises(RuntimeError):module.apply(package,source,root/'backups')
   self.assertTrue(all(p.read_text()=='version=1\n' for p in source.rglob('*.py')))
 def test_supported_version_baselines_install_without_changing_other_files(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);package,source=self.fixture(root);manifest=json.loads((package/'matrix-update.json').read_text())
   for hashes in manifest.values():hashes['before']=[hashes['before'],'another-supported-version']
   (package/'matrix-update.json').write_text(json.dumps(manifest));(source/'owner-config').write_text('unchanged')
   with patch.object(module.os,'chown'),patch.object(module.subprocess,'run'),patch.object(module.time,'sleep'):
    module.apply(package,source,root/'backups')
   self.assertTrue(all(p.read_text()=='version=2\n' for p in source.rglob('*.py')))
   self.assertEqual((source/'owner-config').read_text(),'unchanged')
 def test_unexpected_source_rejected_before_restart_or_mutation(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);package,source=self.fixture(root);(source/'pedalbridge/midi.py').write_text('owner_change=True\n')
   with patch.object(module.subprocess,'run') as run:
    with self.assertRaises(RuntimeError):module.apply(package,source,root/'backups')
    run.assert_not_called()
   self.assertEqual((source/'pedalbridge/server.py').read_text(),'version=1\n')
