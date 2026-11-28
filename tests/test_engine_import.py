"""The Pi service must resolve vendored code without depending on its cwd."""
import os,pathlib,subprocess,sys,tempfile,unittest
class SourceImportTests(unittest.TestCase):
 def test_engine_import_outside_repository(self):
  root=pathlib.Path(__file__).resolve().parents[1]
  code="import sys;sys.path.insert(0,sys.argv[1]);from pedalbridge.qc_engine import backend;assert str(backend.ROOT)==sys.argv[1];assert (backend.ROOT/'third_party/pyquadcortex').is_dir()"
  env=dict(os.environ);env.pop('PYTHONPATH',None)
  with tempfile.TemporaryDirectory() as cwd:subprocess.run([sys.executable,'-c',code,str(root)],cwd=cwd,env=env,check=True,capture_output=True)
