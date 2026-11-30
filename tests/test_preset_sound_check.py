"""Import preflight reads the destination and gates writes on explicit consent."""
import pathlib,sys,types,unittest
from unittest.mock import patch
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]),'third_party/pyquadcortex']
import test_preset_files
from pedalbridge.qc_engine import preset_files as files

class SoundCheckTests(unittest.TestCase):
 def setup_import(self):
  b,key=test_preset_files.PresetFilesTests().engine();row=b.preset.chains[0]
  capture=row.models.add(hash=14000,column=2);param=capture.params.add(index=5)
  param.param_values.add(string_value='a'*64+'Clean amp');param.param_values.add(string_value='b'*64+'Lead amp')
  loader=row.models.add(hash=29001,column=4)
  loader.params.add(index=2).param_values.add(string_value='IR-A');loader.params.add(index=22).param_values.add(string_value='Cab A')
  param=loader.params.add(index=10);param.param_values.add(string_value='none');param.param_values.add(string_value='IR-B')
  loader.params.add(index=23).param_values.add(string_value='Cab B');b.catalog=[{'id':100},{'id':14000},{'id':29001}]
  b.q.list_irs=lambda **kw:[types.SimpleNamespace(key='IR-A',name='Cab A')]
  b.capture_download_error=False
  return b,key
 def inventory(self,**kwargs):return patch('pedalbridge.qc_engine.capture_library.records',**kwargs)
 def test_checks_all_scenes_and_both_ir_slots_by_id_not_name(self):
  b,key=self.setup_import();raw=b.preset.SerializeToString()
  with self.inventory(return_value=types.SimpleNamespace(files=[types.SimpleNamespace(key='a'*64,name='renamed',version='1'),types.SimpleNamespace(key='c'*64,name='Lead amp',version='1')])) as read:
   result=files.sound_check(b,b.preset);read.assert_called_once_with(b,True)
  self.assertEqual(result['missingSounds'],2);self.assertEqual(result['uncheckedSounds'],0)
  self.assertEqual({i['name'] for i in result['sounds'] if i['status']=='missing'},{'Lead amp','Cab B'})
  self.assertEqual(b.sent,[]);self.assertEqual(b.preset.SerializeToString(),raw)
 def test_all_matching_ids_import_without_missing_sound_override(self):
  b,key=self.setup_import();b.q.list_irs=lambda **kw:[types.SimpleNamespace(key=k,name='renamed') for k in ['IR-A','IR-B']]
  found=types.SimpleNamespace(files=[types.SimpleNamespace(key=k*64,name='renamed',version='1') for k in ['a','b']])
  with self.inventory(return_value=found):
   preview=test_preset_files.PresetFilesTests().staged(b)
   self.assertEqual(preview['missingSounds'],0);self.assertEqual(preview['uncheckedSounds'],0)
   files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True))
  self.assertEqual(len(b.sent),1)
 def test_unavailable_library_is_unchecked_not_missing_or_found(self):
  b,key=self.setup_import();b.q.list_irs=lambda **kw:(_ for _ in ()).throw(TimeoutError())
  with self.inventory(side_effect=TimeoutError()):result=files.sound_check(b,b.preset)
  self.assertEqual(result['uncheckedSounds'],4);self.assertEqual(result['missingSounds'],0);self.assertEqual(b.sent,[])
 def test_partial_capture_download_listing_does_not_claim_absent(self):
  b,key=self.setup_import();b.capture_download_error=True
  with self.inventory(return_value=types.SimpleNamespace(files=[types.SimpleNamespace(key='a'*64,name='Clean amp',version='1')])):result=files.sound_check(b,b.preset)
  self.assertEqual(next(i for i in result['sounds'] if i['key']=='a'*64)['status'],'found')
  self.assertEqual(next(i for i in result['sounds'] if i['key']=='b'*64)['status'],'unchecked')
 def test_missing_requires_boolean_consent_matching_preview_and_fresh_check(self):
  for consent,signature in [(None,None),(True,'forged'),('true',None)]:
   b,key=self.setup_import()
   with self.inventory(return_value=types.SimpleNamespace(files=[])):
    preview=test_preset_files.PresetFilesTests().staged(b)
    body=dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True,allowMissingSounds=consent,soundCheck=signature or preview['soundCheck'])
    with self.assertRaisesRegex(ValueError,'Nothing was imported'):files.command(b,body)
   self.assertEqual(b.sent,[]);self.assertIsNotNone(b.file_stage)
 def test_explicit_continue_and_cancel(self):
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):
   preview=test_preset_files.PresetFilesTests().staged(b)
   files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True,allowMissingSounds=True,soundCheck=preview['soundCheck']))
  self.assertEqual(len(b.sent),1);self.assertEqual(b.names,{0:'Synthetic',4:'Imported'})
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):preview=test_preset_files.PresetFilesTests().staged(b)
  files.command(b,dict(action='presetFileCancel',token=preview['token']));self.assertEqual(b.sent,[]);self.assertIsNone(b.file_stage)
 def test_library_change_after_preview_cannot_reuse_old_consent(self):
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):
   preview=test_preset_files.PresetFilesTests().staged(b);b.q.list_irs=lambda **kw:[]
   with self.assertRaisesRegex(ValueError,'Review the sound list again'):
    files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True,allowMissingSounds=True,soundCheck=preview['soundCheck']))
  self.assertEqual(b.sent,[])

if __name__=='__main__':unittest.main()
