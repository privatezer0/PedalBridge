import asyncio,hashlib,importlib.util,json,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import patch
from pedalbridge import windows_devices as devices
from pedalbridge.process_lock import lock_process
from pedalbridge.windows_editors import matches

class WindowsHostTests(unittest.TestCase):
 def test_process_lock_is_exclusive_and_releases_after_close(self):
  with tempfile.TemporaryDirectory() as directory:
   path=pathlib.Path(directory)/'lock';held=lock_process(path)
   code='from pedalbridge.process_lock import lock_process;lock_process('+repr(str(path))+')'
   try:self.assertNotEqual(subprocess.run([sys.executable,'-c',code],capture_output=True).returncode,0)
   finally:held.close()
   with lock_process(path):pass
 def test_windows_state_is_separate_and_under_local_app_data(self):
  from pedalbridge.__main__ import state_directory
  with patch('platform.system',return_value='Windows'),patch.dict('os.environ',{'LOCALAPPDATA':'C:/Users/Test/AppData/Local'}):
   self.assertEqual(str(state_directory()).replace('\\','/'),'C:/Users/Test/AppData/Local/PedalBridge/State')
 def test_physical_stadium_identity_not_adapter_name(self):
  value={'adapters':[{'index':12,'stadium':True,'serial':'test-serial'},{'index':14,'stadium':False,'serial':'wrong'},{'index':15,'stadium':True,'serial':'1&generated'}]}
  with patch.object(devices,'inventory',return_value=value):
   self.assertEqual(devices.usb_interfaces(),{'12'})
   self.assertEqual(devices.usb_identity('12'),hashlib.sha256(b'test-serial').hexdigest())
   self.assertIsNone(devices.usb_identity('14'))
 def test_neighbors_never_scan_or_use_unrelated_interfaces(self):
  value={'adapters':[{'index':12,'stadium':True,'serial':'test'}],'neighbors':[{'index':12,'address':'fe80::1'},{'index':12,'address':'224.0.0.1'},{'index':4,'address':'10.0.0.1'}]}
  with patch.object(devices,'inventory',return_value=value):self.assertEqual(devices.usb_peers(),['fe80::1%12'])
 def test_invalid_address_never_reaches_powershell(self):
  with patch.object(devices.subprocess,'run') as run:
   for value in ("x';Restart-Computer;#",'host.local','fe80::1%bad;name'):self.assertIsNone(devices.route_interface(value))
   run.assert_not_called()
 def test_ambiguous_usb_identity_is_unavailable(self):
  with patch.object(devices,'inventory',return_value={'adapters':[{'index':12,'stadium':True,'serial':'one'},{'index':12,'stadium':True,'serial':'two'}]}):self.assertIsNone(devices.usb_identity('12'))
 def test_official_editor_matches_only_exact_executable(self):
  self.assertTrue(matches('qc',[r'C:\Program Files\Neural DSP\Cortex Control.exe']))
  self.assertFalse(matches('qc',['QCPad.exe','Cortex Control Helper.exe']))
  self.assertTrue(matches('stadium',['HELIX STADIUM.EXE']))
 def test_midi_refuses_unverified_physical_identity(self):
  from pedalbridge import windows_midi as midi
  with patch.object(midi,'physical_usb',return_value=None),patch.object(midi,'outputs',return_value=[(1,('VID_152A&PID_880A','other'))]),patch.object(midi,'send_packets') as send:
   with self.assertRaises(RuntimeError):midi.send_qc({'path':b'test'},'tap',1,1)
   send.assert_not_called()
 def test_runtime_identity_import_and_engine_modules(self):
  from pedalbridge.security import Identity
  from pedalbridge.quad_cortex import QuadCortex
  from pedalbridge.server import Bridge,Target
  with tempfile.TemporaryDirectory() as directory:self.assertEqual(len(Identity(directory).pin),64)
 @unittest.skipUnless(sys.platform=='win32','Native Windows APIs')
 def test_native_windows_read_only_inventory(self):
  from pedalbridge import windows_midi,windows_editors
  value=devices.inventory()
  self.assertIsInstance(value.get('adapters'),list)
  self.assertIsInstance(windows_midi.outputs(),list)
  self.assertIsInstance(windows_editors.running('qc'),bool)
  self.assertIsInstance(windows_editors.running('stadium'),bool)

class WindowsLoopback(unittest.IsolatedAsyncioTestCase):
 async def test_real_zmq_request_reply_on_default_event_loop(self):
  import zmq,zmq.asyncio
  context=zmq.asyncio.Context();server=context.socket(zmq.REP);client=context.socket(zmq.REQ)
  server.setsockopt(zmq.LINGER,0);client.setsockopt(zmq.LINGER,0)
  try:
   port=server.bind_to_random_port('tcp://127.0.0.1');client.connect('tcp://127.0.0.1:'+str(port))
   await client.send(b'read-only-test');self.assertEqual(await asyncio.wait_for(server.recv(),3),b'read-only-test')
   await server.send(b'confirmed');self.assertEqual(await asyncio.wait_for(client.recv(),3),b'confirmed')
  finally:client.close();server.close();context.term()
 async def test_real_tls_auto_connect_status_and_wrong_token(self):
  import ssl
  from pedalbridge.security import Identity
  from pedalbridge.server import Bridge,Target
  with tempfile.TemporaryDirectory() as directory:
   identity=Identity(directory);bridge=Bridge(identity,Target(None),local_pairing=True)
   port=await bridge.start('127.0.0.1',0)
   tls=ssl.create_default_context(cafile=str(pathlib.Path(directory)/'identity.pem'));tls.check_hostname=False
   try:
    async def request(value):
     r,w=await asyncio.open_connection('127.0.0.1',port,ssl=tls);w.write(json.dumps(value).encode()+b'\n');await w.drain();result=json.loads(await asyncio.wait_for(r.readline(),5));w.close();await w.wait_closed();return result
    paired=await request({'protocol':1,'channel':'pair'})
    self.assertTrue(paired['ok'])
    self.assertTrue((await request({'protocol':1,'token':paired['token'],'channel':'status'}))['ok'])
    self.assertFalse((await request({'protocol':1,'token':'invalid','channel':'status'}))['ok'])
   finally:await bridge.stop()
