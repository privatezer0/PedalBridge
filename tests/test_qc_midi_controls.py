import unittest
from pedalbridge.qc_midi_controls import control
class QCMIDIControls(unittest.TestCase):
 def test_only_documented_named_controls_and_values(self):
  self.assertEqual(control('looperRecord',1),(53,127));self.assertEqual(control('looperRecordRelease',0),(53,0));self.assertEqual(control('looperEditor',0),(48,0));self.assertEqual(control('tuner',1),(45,127))
  for action,value in [('cc53',127),('looperRecord',0),('looperPlay',127),('looperRecord',True),('looperRecordRelease',1)]:
   with self.assertRaises(ValueError):control(action,value)

class LinuxMIDIDrain(unittest.TestCase):
 def test_three_byte_packet_is_drained_before_close_without_replay(self):
  from unittest.mock import patch
  import stat,types,struct
  from pedalbridge.linux_qc_midi import send
  events=[]
  with patch('pedalbridge.linux_qc_midi.endpoint',return_value='midiC1D0'),patch('os.open',return_value=22),patch('os.fstat',return_value=types.SimpleNamespace(st_mode=stat.S_IFCHR)),patch('os.write',side_effect=lambda fd,p:(events.append(('write',p)) or 3)),patch('fcntl.fcntl',return_value=0),patch('fcntl.ioctl',side_effect=lambda fd,code,arg:events.append(('drain',code,arg))),patch('os.close',side_effect=lambda fd:events.append(('close',fd))):send({},'looperPlay',1,1)
  self.assertEqual(events,[('write',bytes((0xb0,54,127))),('drain',0x40045731,struct.pack('i',0)),('close',22)])
