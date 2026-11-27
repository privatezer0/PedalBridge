"""Parameter echoes cannot qualify a hidden model as independent audio transport."""
import pathlib,sys,unittest,types
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import two_track
class TwoTrackTests(unittest.TestCase):
 def test_current_firmware_reports_unavailable_even_if_hidden_model_exists(self):
  engine=types.SimpleNamespace(firmware='4.1.1',snapshot=dict(rows=[dict(cells=[dict(id=27002)])]))
  state=two_track.command(engine,dict(action='twoTrackState'));self.assertFalse(state['available']);self.assertFalse(state['supported']);self.assertIn('unavailable',state['reason'])
 def test_no_track_action_can_send_or_access_a_device(self):
  for track in (1,2):
   for control in ('record','play','undo','reverse'):
    with self.assertRaisesRegex(ValueError,'unavailable'):two_track.command(object(),dict(action='twoTrackControl',track=track,control=control,enabled=True))
 def test_hidden_model_generic_controls_stop_before_native_access(self):
  import threading
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as bp
  class NoDevice:
   def __getattr__(self,name):raise AssertionError('Native access attempted: '+name)
  b=Backend.__new__(Backend);b.lock=threading.RLock();b.snapshot=dict(connected=True);b.q=NoDevice();b.preset=bp.BinaryPreset();b.preset.chains.add(row=0).models.add(column=0,hash=27002)
  for action in ('parameter','bypass','move','assign','capture','sceneMode','expression','blockScene','pasteBlock','unassign','expressionBypass','irAssign','looperControl','twoTrackControl'):
   with self.subTest(action=action):
    with self.assertRaisesRegex(ValueError,'No control was sent'):b.command(dict(action=action,row=0,col=0),fresh_context=True)
 def test_hidden_model_cannot_be_placed_through_normal_model_action(self):
  import threading
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as bp
  b=Backend.__new__(Backend);b.lock=threading.RLock();b.snapshot=dict(connected=True);b.q=object();b.catalog=[dict(id=27000)];b.preset=bp.BinaryPreset();b.preset.chains.add(row=0).models.add(column=0,hash=27000)
  with self.assertRaisesRegex(ValueError,'visible device catalog'):b.command(dict(action='model',row=0,col=0,model=27002),fresh_context=True)
 def test_import_rejects_hidden_model_without_rewriting_it(self):
  from pedalbridge.qc_engine.preset_files import validate
  from pyquadcortex.protocol.proto import Preset_pb2 as bp
  p=bp.BinaryPreset();p.chains.add(row=0).models.add(column=0,hash=27002);before=p.SerializeToString()
  with self.assertRaisesRegex(ValueError,'unavailable'):validate(p,{27000})
  self.assertEqual(before,p.SerializeToString())
