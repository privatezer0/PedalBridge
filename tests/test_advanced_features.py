"""Whole-block Scene/clipboard preservation and expression/calibration guards."""
import pathlib,sys,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine.backend import Backend
from pedalbridge.qc_engine import advanced_features as af,calibration
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
class AdvancedTests(unittest.TestCase):
 def engine(self):
  b=Backend.__new__(Backend);b.preset=bp.BinaryPreset();b.scene=0;b.catalog=[dict(id=100)];b.clipboard=None;b.calls=[];r=b.preset.chains.add(row=0);m=r.models.add(column=0,hash=100);p=m.params.add(index=0,scene_mode=True,expression_min=.8,expression_max=.2)
  for i in range(8):p.param_values.add().float_value=i/10
  for i in range(4):
   row=b.preset.bypass.add(row=i)
   for j in range(8):
    c=row.colBypass.add(column=j,sceneMode=True)
    for n in range(8):c.sceneBypass.add(bypass=n%2==0)
  def refresh():b.snapshot=dict(rows=[dict(row=0,cells=[dict(row=0,col=m.column,id=m.hash,name='Synthetic model',category='AMP',parameters=[]) for m in b.preset.chains[0].models if m.hash])])
  b.refresh=refresh;refresh()
  def write(p):
   b.calls.append(p.SerializeToString())
   for row in p.chains:
    for src in row.models:
     dst=next((m for m in b.preset.chains[row.row].models if m.column==src.column),None)
     if dst is None:dst=b.preset.chains[row.row].models.add()
     dst.CopyFrom(src)
   for row in p.bypass:
    for cb in row.colBypass:b.preset.bypass[row.row].colBypass[cb.column].CopyFrom(cb)
  b.q=types.SimpleNamespace(write_preset=write);return b
 def body(self,action,**kw):return dict(action=action,row=0,col=0,context=dict(model=100),**kw)
 def test_disable_scene_bypass_keeps_current_on_off_state_in_all_scenes(self):
  b=self.engine();before=b.model_signatures(b.preset);af.command(b,self.body('blockScene',enabled=False));cb=b.preset.bypass[0].colBypass[0];self.assertFalse(cb.sceneMode);self.assertTrue(all(s.bypass for s in cb.sceneBypass));self.assertEqual(b.model_signatures(b.preset),before);self.assertEqual(len(b.calls),1)
 def test_copy_is_a_deep_snapshot_and_paste_preserves_all_scene_and_range_data(self):
  b=self.engine();clip=af.command(b,self.body('copyBlock'));saved=Backend.model_signature(b.preset.chains[0].models[0]);b.preset.chains[0].models[0].params[0].param_values[0].float_value=.9
  af.command(b,dict(action='pasteBlock',row=0,col=1,token=clip['token']));self.assertEqual(Backend.model_signature(Backend.model_at(b.preset,0,1)),saved);self.assertEqual(list(b.preset.bypass[0].colBypass[1].sceneBypass),list(b.preset.bypass[0].colBypass[0].sceneBypass));self.assertEqual(b.preset.bypass[0].colBypass[1].sceneMode,b.preset.bypass[0].colBypass[0].sceneMode);self.assertEqual(b.preset.bypass[0].colBypass[1].column,1);self.assertEqual(len(b.calls),1)
 def test_paste_never_replaces_existing_block_or_uses_stale_clipboard(self):
  b=self.engine();clip=af.command(b,self.body('copyBlock'))
  for body in [dict(action='pasteBlock',row=0,col=0,token=clip['token']),dict(action='pasteBlock',row=0,col=1,token='stale')]:
   with self.assertRaises(ValueError):af.command(b,body)
  self.assertEqual(b.calls,[])
 def test_scene_and_expression_bypass_conflict_rejected_before_write(self):
  b=self.engine();b.preset.chains[0].models[0].bypass_expression.add(expression=1)
  with self.assertRaisesRegex(ValueError,'Remove expression'):af.command(b,self.body('blockScene',enabled=True))
  with self.assertRaisesRegex(ValueError,'Turn off'):af.command(b,self.body('expressionBypass',pedal=1))
  self.assertEqual(b.calls,[])
 def test_changed_model_context_cannot_copy_or_change_scene_assignment(self):
  b=self.engine()
  for action in ('copyBlock','blockScene'):
   with self.assertRaises(ValueError):af.command(b,dict(action=action,row=0,col=0,enabled=True,context=dict(model=99)))
  self.assertEqual(b.calls,[])
class CalibrationTests(unittest.TestCase):
 def engine(self,plugged):
  m=pa.IOSettingsMessage(xlr1_2_linked=True,out3_4_linked=True)
  for n in (1,2,4,5):m.settings.in_port.add(input_port_id=n)
  for n in (1,2,4,5,6,7,8,9):m.settings.out_port.add(output_port_id=n)
  m.settings.hp_port.level=.5;m.settings.usb_port.level=1;exp=m.settings.exp_port.add(exp_port_id=1,plugged=plugged,level=.5,calibrating=False);calls=[]
  def read(cls,match,timeout):self.assertTrue(match(m));return m
  def send(message):calls.append(message);exp.calibrating=message.settings.exp_port[0].calibrating
  b=types.SimpleNamespace(q=types.SimpleNamespace(_read_state=read,_t=types.SimpleNamespace(send=send)));return b,exp,calls
 def test_absent_pedal_cannot_start_calibration(self):
  b,p,calls=self.engine(False)
  with self.assertRaisesRegex(ValueError,'Connect'):calibration.command(b,dict(action='calibrationStart',pedal=1))
  self.assertEqual(calls,[])
 def test_save_requires_owned_token_and_observed_full_physical_travel(self):
  b,p,calls=self.engine(True);result=calibration.command(b,dict(action='calibrationStart',pedal=1))
  with self.assertRaises(ValueError):calibration.command(b,dict(action='calibrationSave',pedal=1,token=result['token']))
  p.level=0;calibration.command(b,dict(action='calibrationState',pedal=1));p.level=1;state=calibration.command(b,dict(action='calibrationState',pedal=1));self.assertTrue(state['canSave'])
  with self.assertRaises(ValueError):calibration.command(b,dict(action='calibrationSave',pedal=1,token='old'))
  result=calibration.command(b,dict(action='calibrationSave',pedal=1,token=state['token']));self.assertFalse(result['calibrating']);self.assertEqual(len(calls),2)
 def test_foreign_calibration_cannot_be_completed_by_a_new_session(self):
  b,p,calls=self.engine(True);p.calibrating=True
  with self.assertRaises(ValueError):calibration.command(b,dict(action='calibrationSave',pedal=1,token='anything'))
  self.assertEqual(calls,[])
