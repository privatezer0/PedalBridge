"""Checked editing/history boundaries; pure synthetic native state."""
import sys,pathlib,types,threading,unittest,tempfile,json
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine.backend import Backend
from pedalbridge.qc_engine import editor_features as features
from pedalbridge.qc_engine.edit_history import State,History
from pyquadcortex.protocol.proto import Preset_pb2 as bp
class EditingTests(unittest.TestCase):
 def engine(self):
  b=Backend.__new__(Backend);b.lock=threading.RLock();b.preset=bp.BinaryPreset();r=b.preset.chains.add();r.row=0;m=r.models.add();m.hash=100;m.column=1;p=m.params.add();p.index=0;p.param_values.add().float_value=.5
  spec=types.SimpleNamespace(index=0,name='Gain',hidden=False,type='knob',options=[])
  b.cell=lambda body:types.SimpleNamespace(row=0,column=1,wire_model=lambda getter:types.SimpleNamespace(parameters=[spec]))
  b.snapshot={'connected':True,'folder':'synthetic','position':250,'rows':[],'dirty':True};b.calls=[]
  def refresh():b.snapshot.update(features.history(b).view())
  def scene_mode(cell,index,enabled):b.calls.append(('sceneMode',enabled));p.scene_mode=enabled
  def expression(cell,index,pedal,minimum,maximum):b.calls.append(('expression',pedal));p.expression=pedal;p.expression_min=float(minimum);p.expression_max=float(maximum)
  def clear(cell,index):p.expression=0;p.expression_min=0;p.expression_max=1
  b.q=types.SimpleNamespace(catalog={},set_param_scene_mode=scene_mode,set_expression=expression,clear_expression=clear);b.refresh=refresh
  return b,p
 def test_scene_assignment_is_a_separate_flag_and_does_not_change_value(self):
  b,p=self.engine();features.command(b,dict(action='sceneMode',row=0,col=1,index=0,enabled=True));self.assertTrue(p.scene_mode);self.assertEqual(p.param_values[0].float_value,.5);self.assertEqual(b.calls,[('sceneMode',True)])
 def test_expression_reverse_range_and_clear(self):
  b,p=self.engine();features.command(b,dict(action='expression',row=0,col=1,index=0,pedal=2,minimum=.8,maximum=.2));self.assertEqual(p.expression,2);self.assertAlmostEqual(p.expression_min,.8);self.assertAlmostEqual(p.expression_max,.2)
  features.command(b,dict(action='expression',row=0,col=1,index=0,pedal=0));self.assertEqual(p.expression,0)
 def test_conflicting_scene_expression_assignments_rejected_before_send(self):
  b,p=self.engine();p.expression=1
  with self.assertRaisesRegex(ValueError,'Remove'):features.command(b,dict(action='sceneMode',row=0,col=1,index=0,enabled=True))
  self.assertEqual(b.calls,[]);p.expression=0;p.scene_mode=True
  with self.assertRaisesRegex(ValueError,'Unassign'):features.command(b,dict(action='expression',row=0,col=1,index=0,pedal=1))
  self.assertEqual(b.calls,[])
 def test_nonfinite_range_and_wrong_index_rejected(self):
  b,p=self.engine()
  for bad in [float('nan'),float('inf'),1.1,-.1]:
   with self.assertRaises(ValueError):features.command(b,dict(action='expression',row=0,col=1,index=0,pedal=1,minimum=bad))
  with self.assertRaises(ValueError):features.command(b,dict(action='expression',row=0,col=1,index=99,pedal=1))
  self.assertEqual(b.calls,[])
 def record(self,b,p,value=.6,action='parameter'):
  h=features.history(b);h.sync(b);before=State.capture(b);p.param_values[0].float_value=value;h.record(before,State.capture(b),action);return h
 def apply_fake(self,b,target):b.calls.append('restore');b.preset.CopyFrom(target)
 def test_history_never_undoes_before_confirmed_app_boundary(self):
  b,p=self.engine()
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=self.fail):
   with self.assertRaisesRegex(ValueError,'No verified'):features.command(b,dict(action='undo'))
 def test_external_edits_are_tracked_but_changed_presets_start_new_boundary(self):
  b,p=self.engine();h=self.record(b,p);p.param_values[0].float_value=.7;h.sync(b);self.assertEqual(len(h.undo),2)
  b.snapshot['position']=249;h.sync(b);self.assertFalse(h.view()['canUndo'])
 def test_undo_redo_are_once_only_and_confirmed_against_complete_tone(self):
  b,p=self.engine();h=self.record(b,p)
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=self.apply_fake):
   features.command(b,dict(action='undo'));self.assertTrue(h.view()['canRedo']);self.assertFalse(h.view()['canUndo'])
   features.command(b,dict(action='redo'));self.assertTrue(h.view()['canUndo']);self.assertEqual(b.calls,['restore','restore'])
 def test_unconfirmed_restoration_does_not_retry_or_advance_cursor(self):
  b,p=self.engine();h=self.record(b,p)
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=lambda *args:b.calls.append('restore')),patch('pedalbridge.qc_engine.edit_history.time.monotonic',side_effect=[0,7]):
   with self.assertRaisesRegex(RuntimeError,'did not confirm'):features.command(b,dict(action='undo'))
  self.assertEqual(b.calls,['restore']);self.assertEqual(len(h.undo),1);self.assertFalse(h.view()['canUndo']);self.assertTrue(h.blocked)

 def test_unknown_dynamic_metadata_keeps_editor_available_with_strict_history(self):
  b,p=self.engine();p.dynamic_steps.extend(['Only option']);p.param_values[0].float_value=0
  h=features.history(b);h.sync(b);self.assertIsNotNone(h.current)

 def test_save_and_recall_clear_history_even_if_tone_is_identical(self):
  for action in ('save','recall','presetFileImport'):
   b,p=self.engine();h=self.record(b,p);b._command=lambda *args,**kwargs:b.snapshot
   b.command(dict(action=action),fresh_context=True);self.assertFalse(h.view()['canUndo']);self.assertFalse(h.view()['canRedo'])
 def test_structural_and_metadata_edits_retain_complete_history(self):
  for action in ('model','remove','move','split','routing','sceneLabel','sceneColor','sceneCopy'):
   b,p=self.engine();h=self.record(b,p)
   def write(*args,**kwargs):p.param_values[0].float_value=.7;return b.snapshot
   b._command=write;b.command(dict(action=action),fresh_context=True);self.assertEqual(len(h.undo),2)
 def test_uncertain_native_failure_blocks_restoration(self):
  b,p=self.engine();h=self.record(b,p);b._command=lambda *args,**kwargs:(_ for _ in ()).throw(RuntimeError('Uncertain write'))
  with self.assertRaises(RuntimeError):b.command(dict(action='parameter'),fresh_context=True)
  self.assertFalse(h.view()['canUndo']);self.assertFalse(h.view()['canRedo']);self.assertEqual(len(h.undo),1)
 def test_one_hundred_complete_undo_redo_round_trips(self):
  b,p=self.engine();h=features.history(b);h.sync(b);baseline=State.capture(b)
  for i in range(100):
   before=State.capture(b);p.param_values[0].float_value=(i+1)/101;h.record(before,State.capture(b),'parameter')
  final=State.capture(b)
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=self.apply_fake):
   for _ in range(100):features.command(b,dict(action='undo'))
   self.assertEqual(State.capture(b).fingerprint,baseline.fingerprint);self.assertFalse(h.view()['canUndo']);self.assertEqual(len(h.redo),100)
   for _ in range(100):features.command(b,dict(action='redo'))
  self.assertEqual(State.capture(b).fingerprint,final.fingerprint);self.assertFalse(h.view()['canRedo']);self.assertEqual(len(h.undo),100)
 def test_persisted_history_requires_same_device_location_and_native_state(self):
  with tempfile.TemporaryDirectory() as folder:
   b,p=self.engine();b.private=pathlib.Path(folder);b.history_device='synthetic-device';h=self.record(b,p);saved=State.capture(b)
   h2=History();h2.sync(b);self.assertEqual(len(h2.undo),1);self.assertEqual(h2.current.fingerprint,saved.fingerprint)
   b.history_device='another-device';h3=History();h3.sync(b);self.assertFalse(h3.view()['canUndo'])
 def test_corrupt_snapshot_never_authorizes_restore(self):
  with tempfile.TemporaryDirectory() as folder:
   b,p=self.engine();b.private=pathlib.Path(folder);h=self.record(b,p);entry=json.loads((h.storage/'history.json').read_text());(h.storage/(entry['undo'][0][0]['key']+'.state')).write_bytes(b'invalid')
   h2=History();h2.sync(b);self.assertFalse(h2.view()['canUndo']);self.assertFalse(h2.view()['canRedo'])
 def test_new_edit_after_undo_discards_redo(self):
  b,p=self.engine();h=self.record(b,p)
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=self.apply_fake):features.command(b,dict(action='undo'))
  before=State.capture(b);b.preset.scene_labels.append('New scene');h.record(before,State.capture(b),'sceneLabel');self.assertFalse(h.view()['canRedo'])
 def test_default_latching_map_presence_has_same_meaning_but_true_differs(self):
  b,p=self.engine();initial=State.capture(b);b.preset.stomp_is_momentary[2]=False;self.assertEqual(initial.fingerprint,State.capture(b).fingerprint)
  b.preset.stomp_is_momentary[2]=True;self.assertNotEqual(initial.fingerprint,State.capture(b).fingerprint)

 def test_unsolicited_save_or_load_resets_even_when_tone_bytes_do_not_change(self):
  b,p=self.engine();b.history_reset=0;h=self.record(b,p);b.history_reset=1;h.sync(b);self.assertFalse(h.view()['canUndo']);self.assertFalse(h.view()['canRedo'])
 def test_late_clean_flag_after_undo_does_not_discard_redo(self):
  b,p=self.engine();h=self.record(b,p)
  with patch('pedalbridge.qc_engine.edit_history.apply',side_effect=self.apply_fake):features.command(b,dict(action='undo'))
  b.snapshot['dirty']=False;h.sync(b);self.assertTrue(h.view()['canRedo']);self.assertFalse(h.view()['canUndo'])
 def test_disabled_two_track_cannot_be_written_through_history(self):
  from pedalbridge.qc_engine.edit_history import apply
  b,p=self.engine();target=bp.BinaryPreset();target.CopyFrom(b.preset);target.chains[0].models[0].hash=27002
  with self.assertRaisesRegex(ValueError,'2-Track'):apply(b,target)
  self.assertEqual(b.calls,[])

 def test_idle_polling_does_not_unlock_uncertain_partial_restoration(self):
  b,p=self.engine();h=self.record(b,p);h.invalidate();p.param_values[0].float_value=.73;h.sync(b);self.assertTrue(h.blocked);self.assertFalse(h.view()['canUndo'])
 def test_explicit_refresh_recovers_from_uncertainty_at_actual_state(self):
  b,p=self.engine();h=self.record(b,p);h.invalidate();b._command=lambda *args,**kwargs:b.snapshot
  b.command(dict(action='refresh'),fresh_context=True);self.assertFalse(h.blocked);self.assertFalse(h.view()['canUndo'])
 def test_clean_state_after_offline_save_does_not_restore_old_cursor(self):
  with tempfile.TemporaryDirectory() as folder:
   b,p=self.engine();b.private=pathlib.Path(folder);self.record(b,p);b.snapshot['dirty']=False;h=History();h.sync(b);self.assertFalse(h.view()['canUndo'])

 def test_partial_restore_is_not_followed_by_more_writes_after_pedal_load(self):
  from pedalbridge.qc_engine.edit_history import apply
  b,p=self.engine();b.history_reset=0;target=bp.BinaryPreset();target.CopyFrom(b.preset);target.chains[0].models[0].hash=200
  def remove(*args):b.calls.append('delete');b.history_reset+=1
  b.q.remove_block=remove;b.q.set_block=lambda *args:b.calls.append('add')
  with self.assertRaisesRegex(RuntimeError,'saved or loaded'):apply(b,target)
  self.assertEqual(b.calls,['delete'])
 def test_uncertain_history_blocks_new_model_edit_until_refresh(self):
  b,p=self.engine();h=self.record(b,p);h.invalidate();b._command=lambda *args,**kwargs:self.fail('No new write before Refresh')
  with self.assertRaisesRegex(ValueError,'Refresh'):b.command(dict(action='model'),fresh_context=True)

 def test_missing_capture_is_refused_before_first_destructive_write(self):
  from pedalbridge.qc_engine.edit_history import apply
  b,p=self.engine();target=bp.BinaryPreset();target.CopyFrom(b.preset);m=target.chains[0].models[0];m.hash=14000
  parameter=m.params.add(index=5);parameter.param_values.add().string_value='a'*64+'Synthetic missing Capture'
  with patch('pedalbridge.qc_engine.capture_library.records',return_value=types.SimpleNamespace(files=[])):
   with self.assertRaisesRegex(ValueError,'no longer available'):apply(b,target)
  self.assertEqual(b.calls,[])

 def test_splitter_restore_uses_write_address_not_readback_hash(self):
  from pedalbridge.qc_engine.edit_history import apply
  b,p=self.engine();row=b.preset.chains[0];control=row.combined_splitter.add(hash=10004)
  for n in range(3):control.params.add().param_values.add().float_value=.5
  legacy=row.splitter.add(hash=10002);legacy.params.add().param_values.add().float_value=.5
  target=bp.BinaryPreset();target.CopyFrom(b.preset);target.chains[0].combined_splitter[0].params[2].param_values[0].float_value=.25;target.chains[0].splitter[0].params[0].param_values[0].float_value=.25
  calls=[];b.q.set_param=lambda target,index,value,**kw:calls.append((target,index,float(value)));apply(b,target)
  self.assertEqual(len(calls),1);target,index,value=calls[0];self.assertEqual(target.collection,'combined_splitter');self.assertEqual(index,2);self.assertEqual(value,.25)

 def test_time_signature_restores_all_accents_after_signature(self):
  from pedalbridge.qc_engine.edit_history import apply
  b,p=self.engine();tempo=b.preset.tempoProgramData.add(hash=25000)
  for n in range(23):tempo.params.add().param_values.add().float_value=.5
  target=bp.BinaryPreset();target.CopyFrom(b.preset);target.tempoProgramData[0].params[6].param_values[0].float_value=.25
  calls=[];b.q.set_param=lambda target,index,value,**kw:calls.append(index);apply(b,target)
  self.assertEqual(calls,[6]+list(range(10,23)))
