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
  b.capture_download_error=False;b.scene=0
  original_refresh=b.refresh
  def refresh():original_refresh();b.snapshot["scene"]=b.scene
  b.refresh=refresh;b.refresh()
  b.q.switch_scene=lambda scene:setattr(b,"scene",scene)
  def set_bypass(cell,value):
   c=b.preset.bypass[cell.row].colBypass[cell.column]
   if c.sceneMode:c.sceneBypass[b.scene].bypass=value
   else:
    for v in c.sceneBypass:v.bypass=value
  b.q.set_bypass=set_bypass
  def patch_bypass(p):
   for row in p.bypass:
    target=next(r for i,r in enumerate(b.preset.bypass) if (r.row if r.HasField('row') else i)==row.row)
    for col in row.colBypass:target.colBypass[col.column].CopyFrom(col)
  b.q.write_preset=patch_bypass;b.q.recall_preset=lambda *args,**kwargs:True;b.q.save_current_preset=lambda *args,**kwargs:True
  return b,key
 def inventory(self,**kwargs):return patch('pedalbridge.qc_engine.capture_library.records',**kwargs)
 def test_checks_all_scenes_and_both_ir_slots_by_id_not_name(self):
  b,key=self.setup_import();raw=b.preset.SerializeToString()
  with self.inventory(return_value=types.SimpleNamespace(files=[types.SimpleNamespace(key='a'*64,name='renamed',version='1'),types.SimpleNamespace(key='c'*64,name='Lead amp',version='1')])) as read:
   result=files.sound_check(b,b.preset);read.assert_called_once_with(b,True)
  self.assertEqual(result['missingSounds'],2);self.assertEqual(result['uncheckedSounds'],0)
  self.assertEqual({i['name'] for i in result['sounds'] if i['status']=='missing'},{'Lead amp','Cab B'})
  self.assertEqual(b.sent,[]);self.assertEqual(b.preset.SerializeToString(),raw)
 def test_available_irs_cleared_by_loading_are_reassigned_before_save(self):
  b,key=self.setup_import();loader=b.preset.chains[0].models[2]
  for param in loader.params:
   if param.index==10:
    for v in param.param_values:v.string_value='IR-B'
  b.q.list_irs=lambda **kwargs:[types.SimpleNamespace(key='IR-A',name='Cab A'),types.SimpleNamespace(key='IR-B',name='Cab B')]
  sent=b.q._t.send
  def create(message):
   sent(message)
   if message.HasField('preset_payload'):
    for model in b.preset.chains[0].models:
     if model.hash==29001:
      for param in model.params:
       if param.index in (2,10,22,23):
        for v in param.param_values:v.string_value=''
  b.q._t.send=create;assigned=[]
  def set_ir(cell,entry,slot=0):
   assigned.append((cell.row,cell.column,entry.key,slot))
   for param in b.preset.chains[0].models[2].params:
    if param.index in ((2 if slot==0 else 10),(22 if slot==0 else 23)):
     for v in param.param_values:v.string_value=entry.key if param.index in (2,10) else entry.name
  b.q.set_ir=set_ir
  entries=[types.SimpleNamespace(key=k*64,name=n,version='1') for k,n in [('a','Clean amp'),('b','Lead amp')]]
  with self.inventory(return_value=types.SimpleNamespace(files=entries)):
   preview=test_preset_files.PresetFilesTests().staged(b)
   self.assertEqual(preview['missingSounds'],0)
   files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True))
  self.assertEqual([x[2:] for x in assigned],[('IR-A',0),('IR-B',1)])
 def test_native_capture_reset_is_restored_and_missing_blocks_bypassed(self):
  b,key=self.setup_import();capture=b.preset.chains[0].models[1];capture.params.add(index=0).param_values.add(float_value=.42)
  sent=b.q._t.send
  def native_create(message):
   sent(message)
   if not message.HasField('preset_payload'):return
   for model in b.preset.chains[0].models:
    for i,param in enumerate(model.params):
     index=param.index if param.HasField('index') else i
     for v in param.param_values:
      if model.hash==14000 and index==5:v.string_value='c'*64+'Native fallback'
      if model.hash==14000 and index==0:v.float_value=.5
      if model.hash==29001 and (index==23 or index==10 and v.string_value=='IR-B'):v.string_value=''
  b.q._t.send=native_create
  with self.inventory(return_value=types.SimpleNamespace(files=[])):
   preview=test_preset_files.PresetFilesTests().staged(b)
   def restore(engine,target):engine.preset.CopyFrom(target)
   with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=restore) as applied:
    files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True,allowMissingSounds=True,soundCheck=preview['soundCheck']))
   applied.assert_called_once()
  capture=b.preset.chains[0].models[1];gain=next(p for p in capture.params if p.index==0)
  self.assertAlmostEqual(gain.param_values[0].float_value,.42,places=6)
  for col in [2,4]:self.assertTrue(all(v.bypass for v in b.preset.bypass[0].colBypass[col].sceneBypass))
 def test_initial_capture_reset_allowance_never_hides_other_blocks(self):
  b,key=self.setup_import();clone=type(b.preset)();clone.CopyFrom(b.preset)
  expected=files.loading_signature(b,b.preset,{})
  clone.chains[0].models[0].params[0].param_values[0].float_value=.321
  self.assertNotEqual(files.loading_signature(b,clone,{}),expected)
 def test_missing_sound_normalization_does_not_hide_other_control_changes(self):
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):check=files.sound_check(b,b.preset)
  mask=files.unresolved_fields(b.preset,check);expected=files.import_signature(b,b.preset,mask)
  clone=type(b.preset)();clone.CopyFrom(b.preset)
  for model in clone.chains[0].models:
   for i,param in enumerate(model.params):
    index=param.index if param.HasField('index') else i
    for v in param.param_values:
     if (index,0) in mask.get((0,model.column),set()):v.string_value=''
  self.assertEqual(files.import_signature(b,clone,mask),expected)
  clone.chains[0].models[0].params[0].param_values[0].float_value=.123
  self.assertNotEqual(files.import_signature(b,clone,mask),expected)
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
  self.assertGreaterEqual(len(b.sent),1);self.assertEqual(b.names,{0:'Synthetic',4:'Imported'})
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):preview=test_preset_files.PresetFilesTests().staged(b)
  files.command(b,dict(action='presetFileCancel',token=preview['token']));self.assertEqual(b.sent,[]);self.assertIsNone(b.file_stage)
 def test_library_change_after_preview_cannot_reuse_old_consent(self):
  b,key=self.setup_import()
  with self.inventory(return_value=types.SimpleNamespace(files=[])):
   preview=test_preset_files.PresetFilesTests().staged(b);b.q.list_irs=lambda **kw:[]
   with self.assertRaisesRegex(ValueError,'sound list needs checking again'):
    files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True,allowMissingSounds=True,soundCheck=preview['soundCheck']))
  self.assertEqual(b.sent,[])

if __name__=='__main__':unittest.main()
