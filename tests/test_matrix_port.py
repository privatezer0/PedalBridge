"""The Linux mixer opens ALSA once per window, never once per fader sample."""
import types,unittest
from unittest.mock import AsyncMock,Mock,patch
from pedalbridge.midi import USBMIDI
class MatrixPortTests(unittest.IsolatedAsyncioTestCase):
 async def test_one_open_multiple_sends_and_close(self):
  port=Mock();factory=Mock(return_value=port)
  midi=USBMIDI();midi.inspect=AsyncMock(return_value={'online':True,'device':'fixture','port':2})
  with patch('pedalbridge.midi.platform.system',return_value='Linux'),patch.dict('sys.modules',rtmidi=types.SimpleNamespace(MidiOut=factory)):
   await midi.open_matrix('fixture')
   for value in [20,40,80]:await midi.send_matrix('fixture',[[0xb4,11,value]])
   self.assertEqual(midi.inspect.await_count,1);factory.assert_called_once();port.open_port.assert_called_once_with(2)
   self.assertEqual(port.send_message.call_count,3)
   await midi.close_matrix();port.close_port.assert_called_once();port.delete.assert_called_once()
   with self.assertRaises(RuntimeError):await midi.send_matrix('fixture',[[0xb4,11,100]])
 async def test_wrong_physical_device_never_opens(self):
  midi=USBMIDI();midi.inspect=AsyncMock(return_value={'online':True,'device':'other','port':2})
  with self.assertRaises(RuntimeError):await midi.open_matrix('fixture')
