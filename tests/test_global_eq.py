"""Complete-state readback and source-defined EQ unit conversions."""
import pathlib,sys,types,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import global_eq as eq
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class EQTests(unittest.TestCase):
 def setUp(self):
  self.directory=tempfile.TemporaryDirectory(dir='work');self.addCleanup(self.directory.cleanup);self.message=pa.GlobalEQMessage(bypassed=True)
  for index in range(28):self.message.parameters.add(parameter_index=index,value=.5 if index<26 else 0)
  self.calls=[]
  def read(cls,match,timeout):self.assertTrue(match(self.message));return self.message
  def set_(i,v):self.calls.append((i,float(v)));self.message.parameters[i].value=float(v)
  def bypass(v):self.calls.append(('bypass',v));self.message.bypassed=v
  self.engine=types.SimpleNamespace(q=types.SimpleNamespace(_read_state=read,set_global_eq_band=set_,set_global_eq_bypassed=bypass),private=pathlib.Path(self.directory.name))
 def send(self,**b):return eq.command(self.engine,dict(action='globalEQSet',eqSignature=eq.view(self.message)['signature'],**b))
 def test_frequency_skew_q_and_output_ranges_match_desktop_definitions(self):
  self.send(band=1,field='frequency',value=1000);self.assertAlmostEqual(self.calls[-1][1],((1000-20)/19980)**.3)
  self.send(band=1,field='q',value=.707);self.assertAlmostEqual(self.calls[-1][1],(.707-.1)/9.9)
  self.send(field='output',value=-.5);self.assertAlmostEqual(self.calls[-1][1],.4875);self.assertAlmostEqual(eq.view(self.message)['output'],-.5,places=5)
 def test_only_named_valid_control_and_fresh_signature_may_write(self):
  for args in [dict(band=9,field='gain',value=0),dict(field='rawIndex',value=2),dict(band=1,field='gain',value=float('nan')),dict(band=1,field='type',value=1.5),dict(field='out12',value=1)]:
   with self.assertRaises(ValueError):self.send(**args)
  with self.assertRaises(ValueError):eq.command(self.engine,dict(action='globalEQSet',eqSignature='stale',band=0,field='gain',value=-1))
  self.assertEqual(self.calls,[])
 def test_sparse_bypass_echo_is_not_a_complete_read(self):
  def reader(cls,match,timeout):self.assertFalse(match(pa.GlobalEQMessage(bypassed=False)));self.assertTrue(match(self.message));return self.message
  self.engine.q._read_state=reader;self.assertEqual(len(eq.read(self.engine.q).parameters),28)
 def test_sparse_write_preserves_all_other_parameters_and_private_snapshot(self):
  before=eq.raw(self.message);self.send(band=2,field='gain',value=-1);after=eq.raw(self.message)
  self.assertEqual([i for i in before if before[i]!=after[i]],[10]);self.assertEqual(len(self.calls),1);self.assertEqual(len(list(self.engine.private.glob('*.protobuf'))),1)
 def test_unconfirmed_setting_is_never_retried(self):
  self.engine.q.set_global_eq_band=lambda *args:self.calls.append(args)
  with patch('pedalbridge.qc_engine.global_eq.time.monotonic',side_effect=[0,4]):
   with self.assertRaisesRegex(RuntimeError,'did not confirm'):self.send(band=0,field='gain',value=-1)
  self.assertEqual(len(self.calls),1)
 def test_incomplete_and_nonfinite_state_is_rejected(self):
  with self.assertRaises(RuntimeError):eq.view(pa.GlobalEQMessage(bypassed=True))
  self.message.parameters[0].value=float('nan')
  with self.assertRaises(RuntimeError):eq.view(self.message)
