"""Synthetic QC transport/auth/context checks; never opens a USB device."""
import asyncio,json,ssl,tempfile,threading,types,unittest
from pathlib import Path
from unittest.mock import patch
from pedalbridge.security import Identity
from pedalbridge.server import Bridge,Target
from pedalbridge.quad_cortex import QuadCortex

class NoStadium:
 host=None;generation='none'
 async def refresh(self):pass
 def status(self):return dict(connected=False)
class FakeQC:
 def __init__(self):self.calls=[];self.generation='generation-1';self.device='b'*64
 def status(self):return dict(connected=True,device=self.device,generation=self.generation)
 def valid(self,device,generation):
  if device!=self.device or generation!=self.generation:raise ValueError('Quad Cortex changed')
 def request(self,action,body,device,generation):
  self.valid(device,generation);self.calls.append((action,body));return {'connected':True,'rows':[]}
 async def stop(self):pass
class NetworkQC(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.temp=tempfile.TemporaryDirectory();self.identity=Identity(self.temp.name);self.q=FakeQC();self.b=Bridge(self.identity,NoStadium(),self.q);self.port=await self.b.start('127.0.0.1',0);self.clients=[];self.tls=ssl.create_default_context(cafile=str(Path(self.temp.name)/'identity.pem'));self.tls.check_hostname=False
 async def asyncTearDown(self):
  for r,w in self.clients:w.close()
  await self.b.stop();await asyncio.sleep(.03);self.temp.cleanup()
 async def open(self,channel='qc',**extra):
  r,w=await asyncio.open_connection('127.0.0.1',self.port,ssl=self.tls);self.clients.append((r,w));body=dict(protocol=1,token=self.identity.token,channel=channel,device=self.q.device,generation=self.q.generation);body.update(extra);w.write(json.dumps(body).encode()+b'\n');await w.drain();return r,w,json.loads(await r.readline())
 async def test_status_auth_and_no_lease(self):
  _,_,v=await self.open('qcstatus',token='bad');self.assertFalse(v['ok']);_,_,v=await self.open('qcstatus');self.assertTrue(v['ok']);self.assertIsNone(self.b.qc_writer);self.assertIsNone(self.b.lease)
 async def test_compact_idle_state_is_opt_in_and_changes_are_never_suppressed(self):
  r,w,v=await self.open(compactState=True)
  async def read(number):
   w.write(json.dumps(dict(id=number,action='state',body={})).encode()+b'\n');await w.drain();return json.loads(await r.readline())['result']
  self.assertIn('rows',await read(1));self.assertEqual(await read(2),{'_unchanged':True})
  self.q.request=lambda *args:dict(connected=True,rows=[],scene=2)
  self.assertEqual((await read(3))['scene'],2);self.assertEqual(await read(4),{'_unchanged':True})
 async def test_single_qc_owner_independent_of_stadium(self):
  r,w,v=await self.open();self.assertTrue(v['ok']);_,_,v=await self.open();self.assertFalse(v['ok']);self.assertIsNone(self.b.lease)
  w.write(json.dumps(dict(id=1,action='state',body={})).encode()+b'\n');await w.drain();v=json.loads(await r.readline());self.assertTrue(v['ok']);self.assertEqual(v['id'],1)
 async def test_disconnect_releases_qc_owner(self):
  r,w,v=await self.open();self.assertTrue(v['ok']);w.close();await w.wait_closed()
  for _ in range(30):
   if self.b.qc_writer is None:break
   await asyncio.sleep(.01)
  _,_,v=await self.open();self.assertTrue(v['ok'])
 async def test_no_stadium_configuration_does_not_probe_localhost(self):
  target=Target(None)
  with patch('pedalbridge.server.resolve_target',side_effect=AssertionError('No implicit target')),patch('pedalbridge.server.usb_interfaces',return_value=set()),patch('pedalbridge.server.discover',return_value=[]):await target.refresh()
  self.assertFalse(target.status()['connected'])
 async def test_stale_and_replayed_requests_refused(self):
  _,_,v=await self.open(generation='old');self.assertFalse(v['ok']);r,w,v=await self.open();w.write(b'{"id":1,"action":"state"}\n');await w.drain();await r.readline();w.write(b'{"id":1,"action":"command"}\n');await w.drain();v=json.loads(await r.readline());self.assertFalse(v['ok']);self.assertEqual(len(self.q.calls),1)
 async def test_identity_change_invalidates(self):
  r,w,v=await self.open();self.q.generation='new';w.write(b'{"id":1,"action":"command"}\n');await w.drain();v=json.loads(await r.readline());self.assertFalse(v['ok']);self.assertEqual(self.q.calls,[])
 async def test_oversized_input_refused_without_command(self):
  r,w,v=await self.open();w.write(b'x'*65537+b'\n');await w.drain();v=json.loads(await r.readline());self.assertFalse(v['ok']);self.assertEqual(self.q.calls,[])

class ContextQC(unittest.TestCase):
 def engine(self):
  q=QuadCortex.__new__(QuadCortex);q.backend=types.SimpleNamespace(snapshot=dict(folder='user',position=2,scene=1,rows=[dict(cells=[dict(row=0,col=1,id=123,parameters=[dict(index=0,editable=True,wire=.5)])])]))
  return q
 def test_exact_preset_scene_model_and_parameter(self):
  q=self.engine();b=dict(action='parameter',row=0,col=1,index=0,context=dict(folder='user',position=2,scene=1,model=123,value=.5));q.validate_context(b)
  for key,value in [('position',3),('scene',2),('model',124),('value',.2)]:
   c=dict(b,context=dict(b['context'],**{key:value}))
   with self.assertRaises(ValueError):q.validate_context(c)
 def test_unknown_operations_never_reach_backend(self):
  q=self.engine();q.backend.lock=threading.RLock();q.valid=lambda *a:None
  with self.assertRaises(ValueError):q.request('rawUSB',{},'','')
class MovePreservation(unittest.TestCase):
 def test_native_model_signature_ignores_only_grid_column(self):
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as preset
  p=preset.BinaryPreset();row=p.chains.add();row.row=0;m=row.models.add();m.hash=123;m.column=1
  original=Backend.model_signatures(p);m.column=6
  self.assertEqual(original,Backend.model_signatures(p));m.hash=124
  self.assertNotEqual(original,Backend.model_signatures(p))
 def test_dynamic_combo_meaning_survives_wire_rescaling(self):
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as preset
  p=preset.BinaryPreset();m=p.chains.add().models.add();m.hash=123;m.column=1;v=m.params.add();v.index=4;v.dynamic_steps.extend(['Off','Gate','Amp']);v.dynamic_metadata.extend(['off','gate-id','amp-id']);v.param_values.add().float_value=.5
  a=Backend.model_signature(m);m.column=6;v.ClearField('dynamic_steps');v.ClearField('dynamic_metadata');v.dynamic_steps.extend(['Off','Extra','Gate','Amp']);v.dynamic_metadata.extend(['off','extra-id','gate-id','amp-id']);v.param_values[0].float_value=2/3
  self.assertEqual(a,Backend.model_signature(m));v.param_values[0].float_value=1/3;self.assertNotEqual(a,Backend.model_signature(m))
 def test_sparse_rows_and_columns_are_addresses_not_array_indices(self):
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as preset
  p=preset.BinaryPreset();row=p.chains.add();row.row=2;m=row.models.add();m.hash=123;m.column=6
  self.assertIs(Backend.model_at(p,2,6),m);self.assertIsNone(Backend.model_at(p,2,0));self.assertIsNone(Backend.model_at(p,0,6))
  b=Backend.__new__(Backend);b.preset=p;target=b.cell(dict(row=2,col=6));self.assertEqual((target.row,target.column,target.model_id),(2,6,123))
 def test_trace_never_retains_encrypted_payload(self):
  from pedalbridge.qc_engine.backend import Backend
  import collections
  b=Backend.__new__(Backend);b.trace_enabled=True;b.event_lock=threading.Lock();b.frame_counts=collections.Counter();b.frame_events=collections.deque(maxlen=128)
  b.observe_frame(types.SimpleNamespace(message_type=2,payload=b'synthetic encrypted',encrypted=True))
  self.assertNotIn('payload',b.frame_events[0]);self.assertEqual(b.frame_counts[2],1)
if __name__=='__main__':unittest.main()

class PhysicalPresenceStatus(unittest.TestCase):
 def test_usb_presence_does_not_claim_an_editor_connection(self):
  q=QuadCortex.__new__(QuadCortex);q.lock=threading.RLock();q.backend=types.SimpleNamespace(snapshot={'connected':False});q.device=None;q.generation='generation';q.blocked=False
  with patch.dict('sys.modules',{'hid':types.SimpleNamespace(enumerate=lambda vendor,product:[{'interface_number':5,'usage_page':0}])}):
   status=q.status()
  self.assertTrue(status['usbPresent']);self.assertFalse(status['connected']);self.assertEqual(status['message'],'USB detected · editor unavailable')

class LinuxQCDescriptor(unittest.TestCase):
 def tree(self,root):
  physical=root/'devices/usb3/3-1';interface=physical/'3-1:1.5';node=interface/'0003:152A:880A.0003';node.mkdir(parents=True)
  for p,v in [(physical/'idVendor','152a'),(physical/'idProduct','880a'),(interface/'bInterfaceNumber','05'),(interface/'bInterfaceClass','03')]:p.write_text(v)
  (node/'report_descriptor').write_bytes(bytes.fromhex('05010900a101150026ff008501750895800900818285027508958009009182c0'))
  link=root/'bus/usb/devices';link.mkdir(parents=True);(link/'3-1:1.5').symlink_to(interface)
  link=root/'class/hidraw/hidraw1';link.mkdir(parents=True);(link/'device').symlink_to(node)
  return physical,interface,node
 def test_both_linux_backends_require_exact_qc_descriptor_and_ancestry(self):
  from pedalbridge.quad_cortex import linux_editor_interface
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);physical,interface,node=self.tree(root)
   for path in [b'/dev/hidraw1',b'3-1:1.5']:
    d=dict(path=path,interface_number=5);self.assertTrue(linux_editor_interface(d,root));d['interface_number']=4;self.assertFalse(linux_editor_interface(d,root))
   (physical/'idVendor').write_text('0e41');self.assertFalse(linux_editor_interface(dict(path=b'3-1:1.5',interface_number=5),root));(physical/'idVendor').write_text('152a')
   (node/'report_descriptor').write_bytes(b'unrelated keyboard');self.assertFalse(linux_editor_interface(dict(path=b'/dev/hidraw1',interface_number=5),root))
 def test_arbitrary_paths_missing_nodes_and_ambiguous_descriptors_are_rejected(self):
  from pedalbridge.quad_cortex import linux_editor_interface
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);physical,interface,node=self.tree(root)
   for path in [b'/tmp/hidraw1',b'../../3-1:1.5',b'3-1:1.4',b'/dev/hidraw2']:
    # Only /dev/hidraw names or strict USB topology paths can be used.
    self.assertFalse(linux_editor_interface(dict(path=path,interface_number=5),root))
   other=interface/'extra';other.mkdir();(other/'report_descriptor').write_bytes(b'test')
   self.assertFalse(linux_editor_interface(dict(path=b'3-1:1.5',interface_number=5),root))

 def test_libusb_topology_resolves_only_same_qc_raw_midi_parent(self):
  from pedalbridge.linux_qc_midi import endpoint
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);physical,interface,node=self.tree(root)
   midi=root/'class/sound/midiC2D0';midi.mkdir(parents=True);(midi/'device').symlink_to(physical)
   self.assertEqual(endpoint(dict(path=b'3-1:1.5',interface_number=5),root),'midiC2D0')
   (physical/'idProduct').write_text('4841')
   with self.assertRaises(RuntimeError):endpoint(dict(path=b'3-1:1.5',interface_number=5),root)

class LinuxHIDBoundary(unittest.TestCase):
 def test_partial_write_is_never_retried_and_invalid_report_cannot_reach_device(self):
  from pedalbridge.linux_qc_hid import LinuxHID
  with patch('os.open',return_value=42),patch('os.write',return_value=12) as write,patch('os.close'):
   h=LinuxHID('/dev/hidraw1')
   with self.assertRaises(ValueError):h.write(b'invalid')
   write.assert_not_called()
   with self.assertRaises(OSError):h.write(bytes([2])+bytes(128))
   self.assertEqual(write.call_count,1);h.close();h.close()

class MoveTransactions(unittest.TestCase):
 def engine(self,full=False):
  from pedalbridge.qc_engine.backend import Backend
  from pyquadcortex.protocol.proto import Preset_pb2 as bp
  b=Backend.__new__(Backend);b.lock=threading.RLock();b.snapshot={'connected':True};b.preset=bp.BinaryPreset()
  for r in range(4):
   row=b.preset.chains.add();row.row=r
   for c in range(8):
    m=row.models.add();m.column=c
    if full or r==0 and c in (0,1):
     m.hash=100+c;param=m.params.add();param.expression=1;param.expression_min=.1;param.expression_max=.9;param.scene_mode=True
     for scene in range(8):param.param_values.add().float_value=(r*8+c+scene)/40
  for col in (0,1):
   assignment=b.preset.stomp_mode_assignments.add();assignment.row=0;assignment.column=col;assignment.stomp_index=col+2
  b.calls=[]
  def move(start,end):
   self.assertFalse(Backend.model_at(b.preset,end.row,end.column).hash,'Never drop onto an occupied slot')
   b.calls.append((start.row,start.column,end.row,end.column))
   source=Backend.model_at(b.preset,start.row,start.column);target=Backend.model_at(b.preset,end.row,end.column)
   target.CopyFrom(source);target.column=end.column;source.Clear();source.column=start.column
   for assignment in b.preset.stomp_mode_assignments:
    if (assignment.row,assignment.column)==(start.row,start.column):assignment.row=end.row;assignment.column=end.column
  def exchange(message):
   from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
   self.assertIsInstance(message,pa.GridMoveMessage);self.assertEqual(len(message.move),2)
   first,second=message.move;self.assertTrue(first.is_drop);self.assertFalse(second.is_drop)
   self.assertEqual((first.from_row,first.from_col),(second.to_row,second.to_col));self.assertEqual((first.to_row,first.to_col),(second.from_row,second.from_col))
   b.calls.append(message)
   a=Backend.model_at(b.preset,first.from_row,first.from_col);z=Backend.model_at(b.preset,first.to_row,first.to_col);saved=type(a)();saved.CopyFrom(a)
   a.CopyFrom(z);a.column=first.from_col;z.CopyFrom(saved);z.column=first.to_col
   for assignment in b.preset.stomp_mode_assignments:
    key=(assignment.row,assignment.column)
    if key==(first.from_row,first.from_col):assignment.row=first.to_row;assignment.column=first.to_col
    elif key==(first.to_row,first.to_col):assignment.row=first.from_row;assignment.column=first.from_col
  b.q=types.SimpleNamespace(move_block=move,_t=types.SimpleNamespace(send=exchange));b.refresh=lambda:None
  return b
 def test_occupied_swap_preserves_parameters_and_both_models(self):
  b=self.engine();before=b.model_signatures(b.preset)
  b.command(dict(action='move',row=0,col=0,toRow=0,toCol=1),fresh_context=True)
  self.assertEqual(len(b.calls),1);self.assertEqual(b.model_at(b.preset,0,1).hash,100);self.assertEqual(b.model_at(b.preset,0,0).hash,101);self.assertEqual(before,b.model_signatures(b.preset))
 def test_empty_move_needs_one_native_command(self):
  b=self.engine();b.command(dict(action='move',row=0,col=0,toRow=0,toCol=5),fresh_context=True)
  self.assertEqual(b.calls,[(0,0,0,5)])
 def test_all_32_cells_full_swap_preserves_scene_expression_data(self):
  b=self.engine(full=True);before=b.model_signatures(b.preset)
  b.command(dict(action='move',row=0,col=0,toRow=0,toCol=7),fresh_context=True)
  self.assertEqual(len(b.calls),1);self.assertEqual(before,b.model_signatures(b.preset));self.assertEqual(b.model_at(b.preset,0,0).hash,107)
 def test_identical_model_ids_in_full_row_keep_distinct_settings(self):
  b=self.engine(full=True);left=b.model_at(b.preset,0,0);right=b.model_at(b.preset,0,1);right.hash=left.hash
  a,z=b.model_signature(left),b.model_signature(right)
  b.command(dict(action='move',row=0,col=0,toRow=0,toCol=1),fresh_context=True)
  self.assertEqual(b.model_signature(b.model_at(b.preset,0,0)),z);self.assertEqual(b.model_signature(b.model_at(b.preset,0,1)),a)
 def test_cross_row_still_uses_qualified_empty_cell_sequence(self):
  b=self.engine();b.model_at(b.preset,2,1).CopyFrom(b.model_at(b.preset,0,1));b.model_at(b.preset,2,1).column=1
  before=b.model_signatures(b.preset);b.command(dict(action='move',row=0,col=0,toRow=2,toCol=1),fresh_context=True)
  self.assertEqual(len(b.calls),3);self.assertEqual(before,b.model_signatures(b.preset))
 def test_crossing_two_full_rows_rejects_before_any_write(self):
  b=self.engine(full=True)
  with self.assertRaisesRegex(ValueError,'different full rows'):b.command(dict(action='move',row=0,col=0,toRow=2,toCol=1),fresh_context=True)
  self.assertEqual(b.calls,[])
 def test_unconfirmed_swap_is_sent_once_without_recreation(self):
  b=self.engine();b.q._t.send=lambda message:b.calls.append(message)
  with patch('pedalbridge.qc_engine.backend.time.monotonic',side_effect=[0,3]):
   with self.assertRaisesRegex(RuntimeError,'not be confirmed'):b.command(dict(action='move',row=0,col=0,toRow=0,toCol=1),fresh_context=True)
  self.assertEqual(len(b.calls),1)
 def test_swap_with_changed_settings_is_rejected_even_when_counts_match(self):
  b=self.engine();send=b.q._t.send
  def corrupt(message):send(message);b.model_at(b.preset,0,1).params[0].param_values[7].float_value=.999
  b.q._t.send=corrupt
  with patch('pedalbridge.qc_engine.backend.time.monotonic',side_effect=[0,3]):
   with self.assertRaisesRegex(RuntimeError,'not be confirmed'):b.command(dict(action='move',row=0,col=0,toRow=0,toCol=1),fresh_context=True)
  self.assertEqual(len(b.calls),1)
 def test_blocked_snapshot_is_exposed_and_refresh_clears_it(self):
  q=QuadCortex.__new__(QuadCortex);q.blocked=True;q.valid=lambda *args:None
  q.backend=types.SimpleNamespace(lock=threading.RLock(),refreshed_at=10**20,snapshot={'connected':True,'rows':[]},command=lambda body:{'connected':True,'rows':[]})
  self.assertTrue(q.request('state',{},'','')['writesBlocked'])
  self.assertFalse(q.request('command',{'action':'refresh'},'','')['writesBlocked']);self.assertFalse(q.blocked)
