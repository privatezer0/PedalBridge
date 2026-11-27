"""Physical I/O type/range/context checks and independent-port preservation."""
import sys,pathlib,types,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import physical_io as io
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class IOTests(unittest.TestCase):
 def setUp(self):
  self.folder=tempfile.TemporaryDirectory(dir='work');self.addCleanup(self.folder.cleanup);self.m=pa.IOSettingsMessage(xlr1_2_linked=True,out3_4_linked=True)
  for n in (1,2,4,5):self.m.settings.in_port.add(input_port_id=n,level=1/6,ground_lift=0,plugged=False)
  for p in self.m.settings.in_port[:2]:p.input_type=0;p.input_zmode=.875
  for n in (1,2,4,5,6,7,8,9):self.m.settings.out_port.add(output_port_id=n,level=40/52,mute=False,ground_lift=0)
  self.m.settings.hp_port.level=40/52;self.m.settings.usb_port.level=1;self.m.settings.usb_port.hp_select=1;self.m.settings.usb_port.dry_wet=0;self.calls=[]
  def read(cls,match,timeout):self.assertTrue(match(self.m));return self.m
  def input_(n,**fields):
   self.calls.append(('inputs',n,fields));p=next(p for p in self.m.settings.in_port if p.input_port_id==n)
   for k,v in fields.items():setattr(p,{'impedance':'input_zmode'}.get(k,k),float(v))
  def output(n,**fields):
   self.calls.append(('outputs',n,fields));family={1,4,5} if n in (1,4,5) else {2,6,7} if n in (2,6,7) else {n}
   for p in self.m.settings.out_port:
    if p.output_port_id in family:
     for k,v in fields.items():setattr(p,k,bool(v) if k=='mute' else float(v))
  self.q=types.SimpleNamespace(_read_state=read,set_input_port=input_,set_output_port=output);self.b=types.SimpleNamespace(q=self.q,private=pathlib.Path(self.folder.name))
 def send(self,**kw):return io.command(self.b,dict(action='physicalIOSet',ioSignature=io.view(self.m)['signature'],**kw))
 def test_source_defined_units_and_real_port_ids(self):
  self.send(kind='inputs',port=4,field='level',value=-.2);self.assertEqual(self.calls[0][1],4);self.assertAlmostEqual(float(self.calls[0][2]['level']),11.8/72)
  self.send(kind='outputs',port=1,field='level',value=-.2);self.assertAlmostEqual(float(self.calls[1][2]['level']),39.8/52)
 def test_unknown_field_port_range_and_stale_context_rejected_without_send(self):
  for kw in [dict(kind='inputs',port=3,field='level',value=0),dict(kind='inputs',port=1,field='plugged',value=1),dict(kind='outputs',port=1,field='level',value=99),dict(kind='inputs',port=1,field='input_type',value=.5)]:
   with self.assertRaises(ValueError):self.send(**kw)
  with self.assertRaises(ValueError):io.command(self.b,dict(action='physicalIOSet',ioSignature='old',kind='inputs',port=1,field='level',value=0))
  self.assertEqual(self.calls,[])
 def test_linked_outputs_can_change_together_but_unrelated_inputs_must_not(self):
  original=self.q.set_output_port
  def bad(*args,**kw):original(*args,**kw);self.m.settings.in_port[0].level=.9
  self.q.set_output_port=bad
  with patch('pedalbridge.qc_engine.physical_io.time.monotonic',side_effect=[0,5]):
   with self.assertRaisesRegex(RuntimeError,'did not confirm'):self.send(kind='outputs',port=1,field='mute',value=1)
  self.assertEqual(len(self.calls),1)
 def test_sparse_echo_does_not_satisfy_complete_read(self):
  def read(cls,match,timeout):self.assertFalse(match(pa.IOSettingsMessage()));self.assertTrue(match(self.m));return self.m
  self.q._read_state=read;io.read(self.q)
 def test_changed_live_expression_position_does_not_invalidate_settings(self):
  p=self.m.settings.exp_port.add(exp_port_id=1,level=.2,plugged=True);before=io.view(self.m)['signature'];p.level=.8;self.assertEqual(io.view(self.m)['signature'],before)
