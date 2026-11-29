import unittest,tempfile,types,threading
from pathlib import Path
from pedalbridge.qc_engine.backend import Backend
from unittest.mock import patch,AsyncMock
from pedalbridge.official_editor import matches_editor,running_editor
from pedalbridge.server import Target

class OfficialPriority(unittest.IsolatedAsyncioTestCase):
 def test_exact_executable(self):
  self.assertTrue(matches_editor('qc','/Applications/Neural DSP/Cortex Control.app/Contents/MacOS/Cortex Control'))
  self.assertFalse(matches_editor('qc','/Applications/QCPad.app/Contents/MacOS/QCPad'))
  self.assertFalse(matches_editor('stadium','python --description Helix Stadium'))
  self.assertTrue(matches_editor('stadium','/Elsewhere/Helix Stadium.app/Contents/MacOS/Helix Stadium'))
 def test_other_platform_does_not_spawn_process(self):
  with patch('pedalbridge.official_editor.sys.platform','linux'),patch('pedalbridge.official_editor.subprocess.run') as process:
   self.assertFalse(running_editor('stadium'));process.assert_not_called()
 async def test_stadium_releases_and_does_not_probe_until_official_closes(self):
  target=Target('unused');target.host='previous';target.matrix=True;generation=target.generation
  with patch('pedalbridge.server.running_editor',return_value=True),patch('pedalbridge.server.stadium.identity',new_callable=AsyncMock) as probe:
   await target.refresh();self.assertIsNone(target.host);self.assertFalse(target.matrix);self.assertNotEqual(generation,target.generation)
   self.assertTrue(target.status()['officialEditor']);self.assertIn('Close any other editors on this system or other devices',target.status()['message']);self.assertNotIn('Helix Stadium',target.status()['message']);probe.assert_not_called()
   generation=target.generation;await target.refresh();self.assertEqual(generation,target.generation)

 async def test_official_close_requires_new_identity_generation(self):
  target=Target('synthetic');target.host='synthetic';target.route='Wi-Fi/LAN';target.device='test-device'
  before=target.generation
  with patch('pedalbridge.server.running_editor',return_value=True):await target.refresh()
  paused=target.generation;self.assertNotEqual(before,paused)
  with patch('pedalbridge.server.running_editor',return_value=False),patch('pedalbridge.server.usb_interfaces',return_value=[]),patch('pedalbridge.server.resolve_target',return_value=('synthetic','Wi-Fi/LAN')),patch('pedalbridge.server.stadium.identity',new_callable=AsyncMock,return_value='test-device') as probe:
   await target.refresh()
   self.assertEqual(target.host,'synthetic');self.assertTrue(target.status()['connected'])
   self.assertNotEqual(paused,target.generation);self.assertFalse(target.status()['officialEditor']);probe.assert_awaited_once()
 def test_connected_session_closes_before_pause_and_fresh_read_only_reconnect(self):
  from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
  trace=[];handles=[]
  with tempfile.TemporaryDirectory() as directory:
   b=Backend.__new__(Backend);b.private=Path(directory);b.running=True;b.q=None
   b.lock=threading.RLock();b.event_lock=threading.Lock()
   def connector(**kwargs):
    if handles:self.assertTrue(handles[-1].closed)
    class Handle:
     closed=False;catalog={}
     def version(self):return types.SimpleNamespace(zenos_git_hash='4.1.1',device_serial_number='synthetic-unit',device_type=pa.VersionMessage.QC)
     def settings(self):return {}
     def mode(self,**kwargs):return types.SimpleNamespace(mode=0)
     def read_current_preset(self):
      trace.append('read')
      return types.SimpleNamespace(SerializeToString=lambda:b'synthetic private test tone')
     def close(self):self.closed=True;trace.append('closed')
    handle=Handle();handles.append(handle);trace.append('connected');return handle
   def refresh(p=None):
    b.snapshot={'connected':True,'rows':[]}
    if len(handles)==2:b.running=False
   b.connector=connector;b.refresh=refresh
   def sleeping(seconds):
    self.assertTrue(handles[0].closed)
    self.assertTrue(b.snapshot['officialEditor'])
    self.assertEqual(len(handles),1)
    trace.append('paused')
   with patch('pedalbridge.qc_engine.backend.running_editor',side_effect=[False,True,True,False]),patch('pedalbridge.qc_engine.backend.time.sleep',side_effect=sleeping),patch('pedalbridge.qc_engine.backend.catalog_view',return_value=[]):b.run()
   self.assertEqual(trace,['connected','read','closed','paused','paused','connected','read','closed'])
   self.assertEqual(len(handles),2);self.assertTrue(b.snapshot['connected'])
   self.assertEqual(len(list(b.private.glob('live-before-*.preset'))),2)
