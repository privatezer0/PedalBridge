"""Routing writes reject stale controls and preserve the complete effect inventory."""
import sys,pathlib,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine.backend import Backend
from pedalbridge.qc_engine import routing_features as features
from pyquadcortex.protocol.proto import Preset_pb2 as bp

class RoutingTests(unittest.TestCase):
 def engine(self):
  b=Backend.__new__(Backend);b.preset=bp.BinaryPreset();r=b.preset.chains.add();r.row=0;m=r.models.add();m.hash=100;m.params.add().param_values.add().float_value=.5
  parameter=dict(index=0,editable=True,minimum=-40,maximum=12,wire=.5,real=-14,options=[])
  view=dict(row=0,branch=dict(split=-1,mix=-1),controls=dict(output=dict(signature='before',parameters=[parameter])),cells=[])
  b.snapshot=dict(rows=[view,dict(row=1,input=0,cells=[])]);b.calls=[];b.refresh=lambda:None
  class Target:
   def __init__(self,row):self.row=row
   def spec_at(self,index,get):return types.SimpleNamespace(to_normalized=lambda v:(v+40)/52)
  def set_(t,index,value):b.calls.append((t.row,index,float(value)));parameter['wire']=float(value)
  def split(row,start,end):b.calls.append((row,start,end));view['branch']=dict(split=start,mix=end)
  b.q=types.SimpleNamespace(catalog={},set_param=set_,set_split=split);b.target=Target
  return b,view
 def test_row_parameter_uses_its_target_and_checked_scale_once(self):
  b,r=self.engine()
  with patch.dict(features.TARGETS,output=b.target):features.command(b,dict(action='laneParameter',row=0,control='output',index=0,value=-3,context=dict(controlSignature='before')))
  self.assertEqual(len(b.calls),1);self.assertAlmostEqual(b.calls[0][2],37/52)
 def test_stale_signature_or_readonly_or_nonfinite_rejected_before_send(self):
  b,r=self.engine();base=dict(action='laneParameter',row=0,control='output',index=0,value=-3,context=dict(controlSignature='before'))
  for update in [dict(context=dict(controlSignature='stale')),dict(index=9),dict(value=float('nan')),dict(value=99),dict(control='arbitrary')]:
   with patch.dict(features.TARGETS,output=b.target):
    with self.assertRaises(ValueError):features.command(b,base|update)
  self.assertEqual(b.calls,[])
 def test_split_positions_context_and_lower_lane_are_checked(self):
  b,r=self.engine();base=dict(action='split',row=0,split=2,mix=5,context=dict(branch=dict(split=-1,mix=-1)))
  for update in [dict(row=1),dict(split=7,mix=2),dict(split=-1,mix=4),dict(split=8),dict(context=dict(branch=dict(split=0,mix=0)))]:
   with self.assertRaises(ValueError):features.command(b,base|update)
  b.snapshot['rows'][1]['cells']=[dict(id=100)]
  with self.assertRaisesRegex(ValueError,'lower row'):features.command(b,base)
  self.assertEqual(b.calls,[])
 def test_create_branch_confirms_without_changing_effects(self):
  b,r=self.engine();features.command(b,dict(action='split',row=0,split=2,mix=5,context=dict(branch=dict(split=-1,mix=-1))));self.assertEqual(b.calls,[(0,2,5)])
 def test_changed_effect_after_write_is_uncertain_never_retried(self):
  b,r=self.engine();original=b.q.set_param
  def destructive(*args):original(*args);b.preset.chains[0].models[0].hash=999
  b.q.set_param=destructive
  with patch.dict(features.TARGETS,output=b.target),patch('pedalbridge.qc_engine.editor_features.time.monotonic',side_effect=[0,4]):
   with self.assertRaisesRegex(RuntimeError,'not confirmed'):features.command(b,dict(action='laneParameter',row=0,control='output',index=0,value=-3,context=dict(controlSignature='before')))
  self.assertEqual(len(b.calls),1)
