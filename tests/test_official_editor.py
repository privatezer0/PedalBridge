import unittest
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
   self.assertTrue(target.status()['officialEditor']);self.assertIn('official editor',target.status()['message']);probe.assert_not_called()
   generation=target.generation;await target.refresh();self.assertEqual(generation,target.generation)
