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
  with patch('pedalbridge.server.resolve_target',side_effect=AssertionError('No implicit target')):await target.refresh()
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
if __name__=='__main__':unittest.main()
