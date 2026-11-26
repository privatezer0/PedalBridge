import asyncio,json,tempfile,threading,time,unittest
from pathlib import Path
from unittest.mock import patch
from pedalbridge.__main__ import persist_status
class StatusIO(unittest.IsolatedAsyncioTestCase):
    async def test_slow_status_storage_does_not_block_event_loop(self):
        entered=threading.Event();finished=threading.Event()
        def slow_write(path,data):
            entered.set();time.sleep(.25);finished.set()
        with patch('pedalbridge.__main__.private_write',side_effect=slow_write):
            task=asyncio.create_task(persist_status(Path('synthetic'),{'listening':True}))
            for _ in range(100):
                if entered.is_set():break
                await asyncio.sleep(.001)
            self.assertTrue(entered.is_set())
            await asyncio.sleep(.02)
            self.assertFalse(finished.is_set(),'Disk write blocked relay event loop')
            await task
    async def test_status_remains_private_atomic_json(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'status.json'
            await persist_status(path,{'listening':True})
            self.assertEqual(json.loads(path.read_text()),{'listening':True})
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            self.assertFalse(path.with_suffix('.json.new').exists())
