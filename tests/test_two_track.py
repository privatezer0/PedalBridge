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
