"""Looper transport confirmation, empty-buffer protection and bounded status."""
import pathlib,sys,types,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import looper_features as lf
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
class LooperTests(unittest.TestCase):
 def engine(self):
  p=bp.BinaryPreset();m=p.chains.add(row=0).models.add(column=1,hash=27000)
  for i in range(23):m.params.add().param_values.add(float_value=1 if i in (13,14) else 0)
  status=pa.LooperMessage();status.status.state=1;status.status.progress=float('nan');calls=[]
  def midi(action,value):
   calls.append((action,value))
   if action=='looperRecord':status.status.state=1 if status.status.state==5 else 5
   if action=='looperRecordRelease':status.status.state=1
   if action=='looperHalf':status.status.half_speed=int(not status.status.half_speed)
   if action=='looperPunch':status.status.state=2 if status.status.state==10 else 10
   if action=='looperPunchRelease':status.status.state=2
   if action=='looperDuplicate':status.sync_start_waiting=not status.sync_start_waiting
   if action=='looperPlay':status.status.state=1 if status.status.state in (2,9) else 2
  b=types.SimpleNamespace(preset=p,q=types.SimpleNamespace(looper=lambda timeout:status),midi=midi)
  return b,status,calls
 def send(self,b,control,**extra):return lf.command(b,dict(action='looperControl',control=control,loopSignature=lf.read(b)['signature'],**extra))
 def test_status_handles_implicit_parameter_indices_and_nonfinite_meter(self):
  b,s,c=self.engine();self.assertFalse(lf.read(b)['recordMomentary']);b.preset.chains[0].models[0].params[13].param_values[0].float_value=0;view=lf.read(b);self.assertTrue(view['recordMomentary']);self.assertEqual(view['progress'],0);self.assertEqual(view['col'],1)
 def test_implicit_grid_coordinates_are_not_mistaken_for_row_zero(self):
  b,s,c=self.engine();m=bp.Model();m.CopyFrom(b.preset.chains[0].models[0]);b.preset.ClearField('chains')
  for row in range(4):
   r=b.preset.chains.add()
   for col in range(8):
    target=r.models.add()
    if(row,col)==(2,6):target.CopyFrom(m);target.ClearField('column')
  v=lf.read(b);self.assertEqual((v['row'],v['col']),(2,6))
 def test_stale_or_arbitrary_commands_never_send_midi(self):
  b,s,c=self.engine()
  for body in [dict(control='record',loopSignature='old'),dict(control='raw',loopSignature=lf.read(b)['signature'])]:
   with self.assertRaises(ValueError):lf.command(b,dict(action='looperControl',**body))
  self.assertEqual(c,[])
 def test_empty_loop_cannot_play_duplicate_reverse_or_undo(self):
  b,s,c=self.engine()
  for control in ('play','duplicate','reverse','undo','oneShot'):
   with self.assertRaises(ValueError):self.send(b,control)
  self.assertEqual(c,[])
 def test_record_arm_and_toggle_off_and_momentary_release_confirm_real_state(self):
  b,s,c=self.engine();self.assertEqual(self.send(b,'record')['state'],5);self.assertEqual(self.send(b,'record')['state'],1);self.send(b,'record');self.assertEqual(self.send(b,'recordRelease')['state'],1);self.assertEqual(c[-1],('looperRecordRelease',0))
 def test_playback_and_half_speed_readback(self):
  b,s,c=self.engine();s.status.loop_length=48000;self.assertEqual(self.send(b,'play')['state'],2);self.assertTrue(self.send(b,'half')['half']);self.assertEqual(self.send(b,'play')['state'],1)
 def test_queued_duplicate_has_explicit_status_and_blocks_unrelated_transport(self):
  b,s,c=self.engine();s.status.loop_length=48000;s.sync_start_waiting=True;view=lf.read(b);self.assertEqual(view['label'],'Waiting for loop boundary')
  with self.assertRaisesRegex(ValueError,'loop boundary'):self.send(b,'play')
  self.assertEqual(c,[])
 def test_duplicate_wait_is_confirmed_and_active_duplicate_can_stop(self):
  b,s,c=self.engine();s.status.loop_length=48000;s.status.state=2;self.assertTrue(self.send(b,'duplicate')['waiting']);self.assertFalse(self.send(b,'duplicate')['waiting']);s.status.state=9;self.assertEqual(lf.read(b)['label'],'Duplicating');self.assertEqual(self.send(b,'play')['state'],1)
 def test_punch_in_out_and_momentary_release_confirm_native_state(self):
  b,s,c=self.engine();s.status.loop_length=48000;s.status.state=2;self.assertTrue(self.send(b,'punch')['punch']);self.assertEqual(self.send(b,'punchRelease')['state'],2);self.assertEqual(c[-1],('looperPunchRelease',0))
 def test_read_signature_ignores_continuously_moving_progress(self):
  b,s,c=self.engine();before=lf.read(b)['signature'];s.status.progress=.5;self.assertEqual(lf.read(b)['signature'],before)
