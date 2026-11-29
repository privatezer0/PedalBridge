import os,subprocess,sys,tempfile,threading,time,types,unittest
from pathlib import Path
from unittest.mock import patch
from pedalbridge.local_usb import DirectUSBLease,direct_usb_requested
from pedalbridge.qc_engine.backend import Backend
from pedalbridge.qc_engine.editor_features import FeatureRejected

class OwnershipTests(unittest.TestCase):
 def test_presence_stale_file_and_active_lock(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'intent';self.assertFalse(direct_usb_requested(path))
   lease=DirectUSBLease(path);lease.acquire();self.assertTrue(direct_usb_requested(path))
   with self.assertRaisesRegex(RuntimeError,'Another QCPad'):DirectUSBLease(path).acquire()
   lease.release();self.assertTrue(path.exists());self.assertFalse(direct_usb_requested(path))
 def test_process_exit_releases_lock_without_deleting_file(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'intent'
   p=subprocess.Popen([sys.executable,'-c','from pedalbridge.local_usb import DirectUSBLease;import sys,time;lease=DirectUSBLease(sys.argv[1]);lease.acquire();print("ready",flush=True);time.sleep(30)',str(path)],stdout=subprocess.PIPE,text=True)
   try:
    self.assertEqual(p.stdout.readline().strip(),'ready');self.assertTrue(direct_usb_requested(path))
   finally:p.terminate();p.wait(timeout=5);p.stdout.close()
   self.assertFalse(direct_usb_requested(path))
 def test_local_intent_is_not_an_official_editor_claim(self):
  b=Backend.__new__(Backend);b.priority_owner=lambda:True
  with patch('pedalbridge.qc_engine.backend.running_editor',return_value=False):
   state=b.priority_state();self.assertTrue(state['directEditor']);self.assertFalse(state.get('officialEditor',False))
   b.lock=threading.RLock()
   with self.assertRaisesRegex(FeatureRejected,'Another editor is using'):b.command({'action':'parameter'})
 def test_official_editor_keeps_priority(self):
  b=Backend.__new__(Backend);b.priority_owner=lambda:True
  with patch('pedalbridge.qc_engine.backend.running_editor',return_value=True):
   state=b.priority_state();self.assertTrue(state['officialEditor']);self.assertFalse(state.get('directEditor',False))
