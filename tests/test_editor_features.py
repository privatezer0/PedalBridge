"""Checked editing/history boundaries; pure synthetic native state."""
import sys,pathlib,types,threading,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine.backend import Backend
from pedalbridge.qc_engine import editor_features as features
from pyquadcortex.protocol.proto import Preset_pb2 as bp
class EditingTests(unittest.TestCase):
 def engine(self):
  b=Backend.__new__(Backend);b.lock=threading.RLock();b.preset=bp.BinaryPreset();r=b.preset.chains.add();r.row=0;m=r.models.add();m.hash=100;m.column=1;p=m.params.add();p.index=0;p.param_values.add().float_value=.5
  spec=types.SimpleNamespace(index=0,name='Gain',hidden=False,type='knob',options=[])
  b.cell=lambda body:types.SimpleNamespace(row=0,column=1,wire_model=lambda getter:types.SimpleNamespace(parameters=[spec]))
  b.snapshot={'connected':True,'folder':'synthetic','position':250,'rows':[]};b.calls=[]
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
 def test_history_never_undoes_before_confirmed_app_boundary(self):
  b,p=self.engine();b.q.undo=lambda:self.fail('Native undo must not be sent')
  with self.assertRaisesRegex(ValueError,'No confirmed'):features.command(b,dict(action='undo'))
 def test_external_edits_and_changed_presets_invalidate_history(self):
  b,p=self.engine();h=features.history(b);h.sync(b);a=h.current;p.param_values[0].float_value=.6;z=features.fingerprint(b);h.record(a,z,'parameter');self.assertTrue(h.view()['canUndo'])
  p.param_values[0].float_value=.7;h.sync(b);self.assertFalse(h.view()['canUndo']);h.record(h.current,h.current+'x','parameter');b.snapshot['position']=249;h.sync(b);self.assertFalse(h.view()['canUndo'])
 def test_undo_redo_are_once_only_and_confirmed_against_expected_tone(self):
  b,p=self.engine();h=features.history(b);h.sync(b);a=h.current;p.param_values[0].float_value=.6;z=features.fingerprint(b);h.record(a,z,'parameter')
  def set_(value):p.param_values[0].float_value=value;b.calls.append(value)
  b.q.undo=lambda:set_(.5);b.q.redo=lambda:set_(.6)
  features.command(b,dict(action='undo'));self.assertTrue(h.view()['canRedo']);self.assertFalse(h.view()['canUndo']);features.command(b,dict(action='redo'));self.assertTrue(h.view()['canUndo']);self.assertEqual(b.calls,[.5,.6])
 def test_unconfirmed_undo_does_not_retry_or_advance_history(self):
  b,p=self.engine();h=features.history(b);h.sync(b);h.record(h.current+'old',h.current,'parameter');b.q.undo=lambda:b.calls.append('undo')
  with patch('pedalbridge.qc_engine.editor_features.time.monotonic',side_effect=[0,4]):
   with self.assertRaisesRegex(RuntimeError,'did not confirm'):features.command(b,dict(action='undo'))
  self.assertEqual(b.calls,['undo']);self.assertTrue(h.view()['canUndo'])

 def test_unknown_dynamic_metadata_keeps_editor_available_with_strict_history(self):
  b,p=self.engine();p.dynamic_steps.extend(['Only option']);p.param_values[0].float_value=0
  h=features.history(b);h.sync(b);self.assertIsNotNone(h.current)

 def test_save_and_recall_clear_history_even_if_tone_is_identical(self):
  for action in ('save','recall'):
   b,p=self.engine();h=features.history(b);h.sync(b);h.record(h.current+'old',h.current,'parameter');b._command=lambda *args,**kwargs:b.snapshot
   b.command(dict(action=action),fresh_context=True);self.assertFalse(h.view()['canUndo']);self.assertFalse(h.view()['canRedo'])

 def test_unqualified_model_and_metadata_edits_do_not_offer_false_native_undo(self):
  for action in ('model','remove','sceneLabel','sceneColor'):
   b,p=self.engine();h=features.history(b);h.sync(b);h.record(h.current+'old',h.current,'parameter')
   def write(*args,**kwargs):p.param_values[0].float_value=.7;return b.snapshot
   b._command=write;b.command(dict(action=action),fresh_context=True);self.assertFalse(h.view()['canUndo'])
 def test_uncertain_native_failure_clears_tracked_history(self):
  b,p=self.engine();h=features.history(b);h.sync(b);h.record(h.current+'old',h.current,'parameter');b._command=lambda *args,**kwargs:(_ for _ in ()).throw(RuntimeError('Uncertain write'))
  with self.assertRaises(RuntimeError):b.command(dict(action='parameter'),fresh_context=True)
  self.assertFalse(h.view()['canUndo']);self.assertFalse(h.view()['canRedo'])

 def test_history_has_no_artificial_sixty_four_edit_limit(self):
  b,p=self.engine();h=features.history(b);h.sync(b)
  for i in range(100):
   before=h.current;p.param_values[0].float_value=(i+1)/101;h.record(before,features.fingerprint(b),'parameter')
  self.assertEqual(len(h.undo),100)
  first=h.undo[0][0]
  def undo():
   item=h.undo[-1]
   # The fake native transport supplies each previously confirmed state.
   value=0.5 if len(h.undo)==1 else (len(h.undo)-1)/101
   p.param_values[0].float_value=value
  b.q.undo=undo
  for _ in range(100):features.command(b,dict(action='undo'))
  self.assertEqual(h.current,first);self.assertFalse(h.view()['canUndo']);self.assertEqual(len(h.redo),100)
  def redo():p.param_values[0].float_value=(len(h.undo)+1)/101
  b.q.redo=redo
  for _ in range(100):features.command(b,dict(action='redo'))
  self.assertFalse(h.view()['canRedo']);self.assertEqual(len(h.undo),100)
