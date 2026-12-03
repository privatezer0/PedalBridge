"""USB-only MIDI adapter. Only validated Matrix packets reach this layer."""
import asyncio, hashlib, json, platform, subprocess
from pathlib import Path


class USBMIDI:
    def __init__(self,helper=None):self.helper=helper;self.process=None;self.lock=asyncio.Lock();self.matrix_port=None
    async def open_matrix(self,device):
        match=await self.inspect()
        if not match.get('online') or match.get('device')!=device:raise RuntimeError('Matching Stadium USB MIDI disconnected')
        if platform.system()=='Linux':
            def open_port():
                import rtmidi
                midi=rtmidi.MidiOut()
                try:midi.open_port(match['port'])
                except BaseException:midi.delete();raise
                return midi
            self.matrix_port=await asyncio.to_thread(open_port)
    async def send_matrix(self,device,packets):
        if platform.system()!='Linux':return await self.send(device,packets)
        midi=self.matrix_port
        if midi is None:raise RuntimeError('Matrix MIDI port closed')
        def send():
            for packet in packets:midi.send_message(packet)
            return {'sent':True}
        return await asyncio.to_thread(send)
    async def close_matrix(self):
        midi=self.matrix_port;self.matrix_port=None
        if midi is not None:
            def close():
                try:midi.close_port()
                finally:midi.delete()
            await asyncio.to_thread(close)
    async def inspect(self):
        if platform.system()=='Darwin':return await self._mac({'action':'inspect'})
        if platform.system()=='Windows':
            from .windows_midi import inspect_stadium
            return await asyncio.to_thread(inspect_stadium)
        return await asyncio.to_thread(self._linux_inspect)
    async def send(self,device,packets):
        if platform.system()=='Darwin':return await self._mac({'action':'send','device':device,'packets':packets})
        if platform.system()=='Windows':
            from .windows_midi import send_stadium
            return await asyncio.to_thread(send_stadium,device,packets)
        return await asyncio.to_thread(self._linux_send,device,packets)
    async def _mac(self,payload):
        if not self.helper:return {'online':False}
        async with self.lock:
            if self.process is None or self.process.returncode is not None:
                self.process=await asyncio.create_subprocess_exec(str(self.helper),stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=8192)
            proc=self.process
            try:
                proc.stdin.write(json.dumps(payload).encode()+b'\n');await proc.stdin.drain()
                out=await asyncio.wait_for(proc.stdout.readline(),5 if payload.get('action')=='inspect' else 2)
                if not out or len(out)>8192:raise RuntimeError('Stadium USB MIDI helper disconnected')
                value=json.loads(out)
                if value.get('error'):raise RuntimeError(value['error'])
                return value
            except BaseException:
                if proc.returncode is None:proc.kill()
                await proc.wait();self.process=None;raise
    async def close(self):
        await self.close_matrix()
        proc=self.process;self.process=None
        if proc and proc.returncode is None:
            proc.stdin.close()
            try:await asyncio.wait_for(proc.wait(),1)
            except asyncio.TimeoutError:proc.kill();await proc.wait()
    @staticmethod
    def _linux_inspect():
        devices=set()
        for file in Path('/sys/bus/usb/devices').glob('*/product'):
            if 'helix stadium' in file.read_text().lower():
                serial=file.parent/'serial'
                if serial.exists():devices.add(hashlib.sha256(serial.read_text().strip().encode()).hexdigest())
        if len(devices)!=1:return {'online':False}
        import rtmidi
        midi=rtmidi.MidiOut()
        try:
            ports=[(i,n) for i,n in enumerate(midi.get_ports()) if 'helix stadium' in n.lower()]
            if len(ports)==1:return {'online':True,'device':next(iter(devices)),'port':ports[0][0]}
            return {'online':False}
        finally:
            try:midi.close_port()
            finally:midi.delete()
    def _linux_send(self,device,packets):
        import rtmidi
        match=self._linux_inspect()
        if not match.get('online') or match.get('device')!=device:raise RuntimeError('Matching Stadium USB MIDI disconnected')
        midi=rtmidi.MidiOut()
        try:
            midi.open_port(match['port'])
            for packet in packets:midi.send_message(packet)
            return {'sent':True}
        finally:
            try:midi.close_port()
            finally:midi.delete()
