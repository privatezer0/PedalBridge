"""Dependency notes inventory all scene asset references without audio transfer."""
import pathlib,sys,unittest,types
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]),'third_party/pyquadcortex']
import test_preset_files
from pedalbridge.qc_engine import preset_files as files
class DependenciesTests(unittest.TestCase):
 def test_capture_and_both_ir_slots_names_ids_locations_all_scenes(self):
  b,_=test_preset_files.PresetFilesTests().engine();row=b.preset.chains[0]
  capture=row.models.add(hash=14000,column=2);capture.params.add(index=5).param_values.add(string_value='capture-A')
  loader=row.models.add(hash=29001,column=4)
  loader.params.add(index=2).param_values.add(string_value='ir-A')
  second=loader.params.add(index=10);second.param_values.add(string_value='');second.param_values.add(string_value='ir-B')
  loader.params.add(index=22).param_values.add(string_value='IR Alpha')
  names=loader.params.add(index=23);names.param_values.add(string_value='');names.param_values.add(string_value='IR Beta')
  with patch('pedalbridge.qc_engine.capture_library.records',return_value=types.SimpleNamespace(files=[types.SimpleNamespace(key='capture-A',name='Capture Alpha')])):
   note=files.dependency_note(b,b.preset)
  for text in ['Capture Alpha','IR Alpha','IR Beta','sound files are not included']:self.assertIn(text,note)
  self.assertEqual(b.sent,[])
  for phrase in ['Cortex Cloud','IR WAV','replacement sounds'] :self.assertIn(phrase,note)
  self.assertNotIn('dependenc',note.lower());self.assertNotIn('Reference ID',note)
 def test_native_capture_hash_and_name_exports_actual_name_without_id(self):
  b,_=test_preset_files.PresetFilesTests().engine();m=b.preset.chains[0].models.add(hash=14000,column=3);m.params.add(index=5).param_values.add(string_value='a'*64+'Studio Clean Amp')
  with patch('pedalbridge.qc_engine.capture_library.records',side_effect=TimeoutError):note=files.dependency_note(b,b.preset)
  self.assertIn('Studio Clean Amp',note);self.assertNotIn('a'*64,note);self.assertNotIn('Sound ID',note);self.assertNotIn('Row 1',note)
 def test_unreadable_names_fall_back_to_exact_ids_and_warning(self):
  b,_=test_preset_files.PresetFilesTests().engine();m=b.preset.chains[0].models.add(hash=14001,column=3);m.params.add(index=5).param_values.add(string_value='missing-ref')
  with patch('pedalbridge.qc_engine.capture_library.records',side_effect=TimeoutError):note=files.dependency_note(b,b.preset)
  self.assertNotIn('missing-ref',note);self.assertIn('Name unavailable',note);self.assertIn('could not be read',note);self.assertEqual(b.sent,[])
 def test_empty_inventory_and_export_sidecar_keep_native_payload(self):
  b,_=test_preset_files.PresetFilesTests().engine();raw=b.preset.SerializeToString();result=files.export(b);self.assertTrue(result['dependencyFilename'].endswith(' - Sounds needed.txt'));self.assertIn('None',result['dependencyText']);self.assertEqual(b.preset.SerializeToString(),raw)
if __name__=='__main__':unittest.main()
