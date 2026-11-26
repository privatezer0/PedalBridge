import json,unittest
from pedalbridge.bluetooth import metadata
class BluetoothMetadata(unittest.TestCase):
    def test_discovery_has_protocol_psm_and_public_fingerprint_without_token(self):
        value=json.loads(metadata(129,'a'*64,'Studio Mac'))
        self.assertEqual(value,{'protocol':2,'psm':129,'pin':'a'*64,'name':'Studio Mac'})
        self.assertNotIn('token',value)
    def test_discovery_name_is_bounded(self):
        self.assertEqual(len(json.loads(metadata(129,'a'*64,'x'*100))['name']),40)

import asyncio,struct
from pedalbridge.bluetooth import Multiplexer,HEADER
class BluetoothStreams(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.input=asyncio.Queue();self.output=asyncio.Queue();self.pending=bytearray()
        async def echo(reader,writer):
            try:
                while data:=await reader.read(16384):writer.write(data);await writer.drain()
            finally:writer.close()
        self.server=await asyncio.start_server(echo,'127.0.0.1',0);port=self.server.sockets[0].getsockname()[1]
        async def receive():return await self.input.get()
        async def send(data):await self.output.put(data)
        async def connect():return await asyncio.open_connection('127.0.0.1',port)
        self.mux=Multiplexer(receive,send,connect);self.task=asyncio.create_task(self.mux.run())
    async def asyncTearDown(self):
        await self.input.put(b'');await asyncio.wait_for(self.task,2);self.server.close();await self.server.wait_closed()
    async def feed(self,kind,number,payload=b'',fragment=False):
        data=HEADER.pack(kind,number,len(payload))+payload
        for piece in ([data[i:i+1] for i in range(len(data))] if fragment else [data]):await self.input.put(piece)
    async def frame(self):
        data=await asyncio.wait_for(self.output.get(),2);kind,number,size=HEADER.unpack_from(data);self.assertEqual(len(data),9+size);return kind,number,data[9:]
    async def test_fragmented_physical_link_keeps_native_streams_independent(self):
        await self.feed(1,1,fragment=True);await self.feed(1,2)
        await self.feed(2,1,b'updates\0\xff',True);await self.feed(2,2,b'commands\x01',True)
        replies=[await self.frame(),await self.frame()]
        self.assertCountEqual(replies,[(2,1,b'updates\0\xff'),(2,2,b'commands\x01')])
        await self.feed(3,1);self.assertEqual(await self.frame(),(3,1,b''))
        await self.feed(2,2,b'still connected');self.assertEqual(await self.frame(),(2,2,b'still connected'))
    async def test_oversized_frame_fails_without_connecting_or_allocating_payload(self):
        await self.input.put(HEADER.pack(2,1,16385))
        with self.assertRaises(ValueError):await self.task
        self.assertEqual(self.mux.channels,{})
        # Replace failed task so common teardown still checks clean EOF.
        self.task=asyncio.create_task(asyncio.sleep(0))
    async def test_disconnect_closes_every_logical_stream(self):
        await self.feed(1,1);await self.feed(1,2);await asyncio.sleep(.03)
        await self.input.put(b'');await asyncio.wait_for(self.task,2)
        self.assertEqual(self.mux.channels,{})

class BluetoothCompression(unittest.TestCase):
    def test_large_native_bytes_are_lossless_and_small_controls_are_plain(self):
        from pedalbridge.bluetooth import encode_frame,unpack_payload
        payload=bytes(range(256))*64
        wire=encode_frame(2,7,payload);kind,number,size=HEADER.unpack_from(wire)
        self.assertEqual((kind,number,size),(4,7,len(wire)-9));self.assertLess(size,1024)
        self.assertEqual(unpack_payload(kind,wire[9:]),payload)
        self.assertEqual(encode_frame(2,7,b'abc'),HEADER.pack(2,7,3)+b'abc')
    def test_bomb_truncation_and_trailing_data_are_rejected(self):
        from pedalbridge.bluetooth import encode_frame,unpack_payload
        data=encode_frame(2,7,b'hello'*1000)[9:]
        for payload in (b'\0\x01\0\0x',data[:-1],data+b'x'):
            with self.assertRaises((ValueError,__import__('zlib').error)):unpack_payload(4,payload)

class BluetoothApplianceConfiguration(unittest.TestCase):
    def test_reverse_discovery_disabled_without_losing_existing_adapter_settings(self):
        import importlib.util,tempfile
        from pathlib import Path
        spec=importlib.util.spec_from_file_location('configure_bluetooth',Path(__file__).parents[1]/'pi/configure-bluetooth.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'main.conf'
            path.write_text('[General]\nName=Existing helper\nReverseServiceDiscovery=true\n[Policy]\nAutoEnable=true\n')
            module.configure(path);module.configure(path)
            import configparser
            config=configparser.ConfigParser();config.read(path)
            self.assertFalse(config.getboolean('General','ReverseServiceDiscovery'))
            self.assertEqual(config['General']['Name'],'Existing helper')
            self.assertTrue(config.getboolean('Policy','AutoEnable'))
