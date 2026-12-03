import asyncio,json,ssl,tempfile,unittest
from pathlib import Path
from unittest.mock import AsyncMock,patch
from pedalbridge.security import Identity
from pedalbridge.server import Bridge,matrix_packets

# Unit transports must not depend on whichever official apps the developer has open.
def setUpModule():
    global official_app
    official_app=patch('pedalbridge.server.running_editor',return_value=False);official_app.start()
def tearDownModule():official_app.stop()

DEVICE='a'*64
PROPERTIES={'global.midi.over.usb.c':1,'global.midi.channel':1,'global.midi.bcchannel':2,'global.midi.matrix.ch.qtr':3,'global.midi.matrix.ch.xlr':4,'global.midi.matrix.ch.phones':5}

class FakeMIDI:
    def __init__(self):self.online=True;self.sent=[]
    async def open_matrix(self,device):self.opened=device
    async def send_matrix(self,device,packets):return await self.send(device,packets)
    async def close_matrix(self):self.opened=None
    async def inspect(self):return {'online':self.online,'device':DEVICE}
    async def send(self,device,packets):self.sent.append((device,packets));return {'sent':True}
class Target:
    def __init__(self,port):self.host='127.0.0.1';self.port=port;self.device=DEVICE;self.generation='generation-1';self.matrix=True;self.usb_device=DEVICE;self.midi=FakeMIDI()
    async def refresh(self):pass
    def status(self):return {'protocol':1,'connected':bool(self.host),'device':self.device,'generation':self.generation,'matrix':self.matrix,'upstream':'USB'}

class MatrixTests(unittest.TestCase):
    def test_matrix_mapping_and_solo_release(self):
        p=matrix_packets({'kind':'strip','output':3,'source':5,'field':'solo','value':127,'channel':5},PROPERTIES)
        self.assertEqual(p,[[0xb4,80,127],[0xb4,80,0]])
        self.assertEqual(matrix_packets({'kind':'panel','output':2,'channel':1},PROPERTIES),[[0xb0,9,8]])
    def test_unavailable_sources_and_changed_channels(self):
        for source,field,value,channel in [(16,'vol_',100,5),(5,'mute',0,5),(5,'program',100,5),(5,'pan_',128,5),(5,'vol_',100,4)]:
            with self.assertRaises(ValueError):matrix_packets({'kind':'strip','output':3,'source':source,'field':field,'value':value,'channel':channel},PROPERTIES)
        with self.assertRaises(ValueError):matrix_packets({'kind':'panel','output':2,'channel':5},PROPERTIES)

class NetworkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory();self.identity=Identity(self.temp.name);self.connections=[]
        async def echo(reader,writer):
            try:
                while data:=await reader.read(65536):writer.write(data);await writer.drain()
            finally:writer.close()
        self.updates=await asyncio.start_server(echo,'127.0.0.1',0);port=self.updates.sockets[0].getsockname()[1]
        # Adjacent target ports are a protocol invariant. Reserve a pair, retry if needed.
        for _ in range(30):
            try:self.commands=await asyncio.start_server(echo,'127.0.0.1',port+1);break
            except OSError:
                self.updates.close();await self.updates.wait_closed();self.updates=await asyncio.start_server(echo,'127.0.0.1',0);port=self.updates.sockets[0].getsockname()[1]
        else:raise RuntimeError('Could not reserve loopback port pair')
        self.target=Target(port);self.bridge=Bridge(self.identity,self.target);self.port=await self.bridge.start('127.0.0.1',0)
        self.tls=ssl.create_default_context(cafile=str(Path(self.temp.name)/'identity.pem'));self.tls.check_hostname=False
    async def asyncTearDown(self):
        for _,writer in self.connections:writer.close()
        await self.bridge.stop();self.updates.close();self.commands.close();await self.updates.wait_closed();await self.commands.wait_closed();await asyncio.sleep(.02);self.temp.cleanup()
    async def request(self,channel,session='session-123456789',**extra):
        reader,writer=await asyncio.open_connection('127.0.0.1',self.port,ssl=self.tls);self.connections.append((reader,writer))
        body=dict(protocol=1,token=self.identity.token,channel=channel,session=session,device=DEVICE,generation=self.target.generation);body.update(extra)
        writer.write(json.dumps(body).encode()+b'\n');await writer.drain();reply=json.loads(await reader.readline());return reader,writer,reply
    async def test_matrix_stream_validates_once_and_closes_with_window(self):
        await self.request('matrix-session')
        settings=AsyncMock(return_value=PROPERTIES)
        with patch('pedalbridge.server.stadium.midi_settings',new=settings):
            r,w,reply=await self.request('matrix-control');self.assertTrue(reply['ok'])
            for value in (20,40,80):
                w.write(json.dumps(dict(kind='strip',output=3,source=5,field='vol_',value=value,channel=5)).encode()+b'\n')
            await w.drain()
            for _ in range(100):
                if len(self.target.midi.sent)==3:break
                await asyncio.sleep(.005)
            self.assertEqual([p[1][0][2] for p in self.target.midi.sent],[20,40,80])
            self.assertEqual(settings.await_count,1)
            w.close();await w.wait_closed();await asyncio.sleep(.03)
            self.assertIsNone(self.target.midi.opened)
            self.assertEqual(self.bridge.lease,'session-123456789')
            r,w,reply=await self.request('matrix-control');self.assertTrue(reply['ok'])
            self.target.generation='changed'
            w.write(json.dumps(dict(kind='clearSolos',output=3,channel=5)).encode()+b'\n');await w.drain()
            await asyncio.wait_for(r.read(),2)
            self.assertEqual(len(self.target.midi.sent),3)
    async def test_matrix_stream_requires_lease_and_rejects_bad_packets(self):
        _,_,reply=await self.request('matrix-control');self.assertFalse(reply['ok'])
        await self.request('matrix-session')
        with patch('pedalbridge.server.stadium.midi_settings',new=AsyncMock(return_value=PROPERTIES)):
            r,w,reply=await self.request('matrix-control');self.assertTrue(reply['ok'])
            _,_,reply=await self.request('matrix-control');self.assertFalse(reply['ok'])
            w.write(b'{"kind":"strip","output":3,"source":5,"field":"vol_","value":200,"channel":5}\n');await w.drain()
            await asyncio.wait_for(r.read(),2)
            self.assertEqual(self.target.midi.sent,[])
    async def test_requires_authentication(self):
        r,w,reply=await self.request('status',token='wrong');self.assertFalse(reply['ok']);self.assertIsNone(self.bridge.lease)
    async def test_status_does_not_take_lease(self):
        r,w,reply=await self.request('status');self.assertTrue(reply['ok']);self.assertTrue(reply['matrix']);self.assertIsNone(self.bridge.lease)
    async def test_streams_are_opaque_and_single_owner(self):
        r,w,reply=await self.request('updates');self.assertTrue(reply['ok']);c,cw,reply=await self.request('commands');self.assertTrue(reply['ok'])
        data=bytes(range(256))*300;cw.write(data);await cw.drain();self.assertEqual(await c.readexactly(len(data)),data)
        _,_,reply=await self.request('commands',session='other-session-12345');self.assertFalse(reply['ok'])
        self.assertEqual(self.bridge.lease,'session-123456789')
    async def test_one_stream_disconnect_closes_other_and_releases_lease(self):
        r,w,_=await self.request('updates');c,cw,_=await self.request('commands');w.close();await w.wait_closed()
        self.assertEqual(await asyncio.wait_for(c.read(),2),b'');await asyncio.sleep(.02);self.assertIsNone(self.bridge.lease)
        r2,w2,reply=await self.request('updates',session='new-session-123456');self.assertTrue(reply['ok'])
    async def test_stale_target_and_usb_unplug_refuse_midi(self):
        await self.request('updates');await self.request('commands');command={'kind':'clearSolos','output':3,'channel':5}
        _,_,reply=await self.request('matrix',generation='old',command=command);self.assertFalse(reply['ok'])
        self.target.midi.online=False;_,_,reply=await self.request('matrix',command=command);self.assertFalse(reply['ok']);self.assertEqual(self.target.midi.sent,[])
    async def test_matrix_checks_actual_channel_and_lease(self):
        await self.request('updates');await self.request('commands');command={'kind':'strip','output':3,'source':5,'field':'solo','value':127,'channel':5}
        with patch('pedalbridge.server.stadium.midi_settings',new=AsyncMock(return_value=PROPERTIES)):
            _,_,reply=await self.request('matrix',command=command);self.assertTrue(reply['ok']);self.assertEqual(self.target.midi.sent[0][1],[[0xb4,80,127],[0xb4,80,0]])
            command['channel']=1;_,_,reply=await self.request('matrix',command=command);self.assertFalse(reply['ok']);self.assertEqual(len(self.target.midi.sent),1)
    async def test_hybrid_matrix_lease_needs_no_native_editor_stream(self):
        r,w,reply=await self.request('matrix-session');self.assertTrue(reply['ok'])
        self.assertEqual(set(self.bridge.channels),{'matrix-session'})
        _,_,reply=await self.request('commands');self.assertFalse(reply['ok'])
        command={'kind':'strip','output':3,'source':5,'field':'pan_','value':64,'channel':5}
        with patch('pedalbridge.server.stadium.midi_settings',new=AsyncMock(return_value=PROPERTIES)):
            _,_,reply=await self.request('matrix',command=command);self.assertTrue(reply['ok'])
        self.assertEqual(len(self.target.midi.sent),1)
        _,_,reply=await self.request('matrix-session',session='other-session-12345');self.assertFalse(reply['ok'])
        self.target.midi.online=False
        _,_,reply=await self.request('matrix',command=command);self.assertFalse(reply['ok']);self.assertEqual(len(self.target.midi.sent),1)
        w.close();await w.wait_closed();await asyncio.sleep(.03);self.assertIsNone(self.bridge.lease)
    async def test_hybrid_matrix_lease_refuses_wifi_only_target(self):
        self.target.matrix=False
        _,_,reply=await self.request('matrix-session');self.assertFalse(reply['ok']);self.assertIsNone(self.bridge.lease)
    async def test_generation_change_closes_session(self):
        r,w,_=await self.request('updates');await self.request('commands');self.target.generation='new';await self.bridge.invalidate()
        self.assertEqual(await asyncio.wait_for(r.read(),2),b'')
    def test_pairing_identity_is_private_and_stable(self):
        second=Identity(self.temp.name);self.assertEqual(second.pin,self.identity.pin);self.assertEqual(second.token,self.identity.token)
        for path in Path(self.temp.name).iterdir():self.assertEqual(path.stat().st_mode&0o777,0o600)

if __name__=='__main__':unittest.main()


class OptionalUSBHealth(unittest.IsolatedAsyncioTestCase):
    async def test_alsa_failure_cannot_drop_healthy_wifi_or_change_its_generation(self):
        from pedalbridge.server import Target as RealTarget
        midi=FakeMIDI();midi.inspect=AsyncMock(side_effect=RuntimeError('ALSA unavailable'))
        target=RealTarget('example.test',mode='wifi',midi=midi)
        with patch('pedalbridge.server.resolve_target',return_value=('192.0.2.8','Wi-Fi/LAN')),patch('pedalbridge.server.stadium.identity',new=AsyncMock(return_value=DEVICE)):
            await target.refresh();generation=target.generation
            for _ in range(3):await target.refresh()
        self.assertTrue(target.status()['connected']);self.assertFalse(target.matrix)
        self.assertEqual(target.generation,generation);self.assertIsNone(target.error)
    def test_wifi_only_does_not_open_an_alsa_client(self):
        from pedalbridge.midi import USBMIDI
        with patch('pedalbridge.midi.Path.glob',return_value=[]),patch.dict('sys.modules',{'rtmidi':None}):
            self.assertEqual(USBMIDI._linux_inspect(),{'online':False})


class ActiveWifiHealth(unittest.IsolatedAsyncioTestCase):
    async def test_active_wifi_uses_existing_streams_not_intrusive_identity_poll(self):
        target=Target(2001);target.matrix=False;target.midi.online=False;target.refresh=AsyncMock()
        bridge=Bridge(None,target);bridge.lease='synthetic-owner'
        await bridge.refresh_target();target.refresh.assert_not_awaited()
        target.midi.inspect=AsyncMock(side_effect=RuntimeError('ALSA unavailable'))
        await bridge.refresh_target();target.refresh.assert_not_awaited()
        bridge.lease=None;await bridge.refresh_target();target.refresh.assert_awaited_once()
    async def test_usb_arrival_still_rechecks_route_and_identity(self):
        target=Target(2001);target.matrix=False;target.refresh=AsyncMock()
        bridge=Bridge(None,target);bridge.lease='synthetic-owner'
        await bridge.refresh_target();target.refresh.assert_awaited_once()
    async def test_disconnect_reason_is_retained_without_payloads(self):
        target=Target(2001);bridge=Bridge(None,target);bridge.lease='synthetic-owner'
        await bridge.invalidate(reason='commands-pedal-closed')
        self.assertEqual(bridge.last_disconnect,'commands-pedal-closed')
        self.assertEqual(bridge.disconnect_counts,{'commands-pedal-closed':1})


class NativeReplyAcknowledgments(unittest.TestCase):
    def test_linux_hint_acks_native_socket_without_changing_payload(self):
        from unittest.mock import Mock
        from pedalbridge.server import quick_ack
        sock=Mock()
        with patch('pedalbridge.server.socket.TCP_QUICKACK',12,create=True):quick_ack(sock)
        sock.setsockopt.assert_called_once_with(__import__('socket').IPPROTO_TCP,12,1)
    def test_unsupported_and_closed_socket_are_harmless(self):
        from unittest.mock import Mock
        from pedalbridge.server import quick_ack
        sock=Mock();sock.setsockopt.side_effect=OSError('closed')
        with patch('pedalbridge.server.socket.TCP_QUICKACK',12,create=True):quick_ack(sock)
        with patch('pedalbridge.server.socket.TCP_QUICKACK',None,create=True):quick_ack(sock)
        self.assertEqual(sock.setsockopt.call_count,1)


class USBEditorWithoutMIDI(unittest.IsolatedAsyncioTestCase):
    async def test_physical_usb_editor_remains_preferred_when_midi_fails(self):
        from pedalbridge.server import Target as RealTarget
        midi=FakeMIDI();midi.inspect=AsyncMock(side_effect=RuntimeError('ALSA unavailable'))
        target=RealTarget('example.test',mode='automatic',midi=midi)
        with patch('pedalbridge.server.resolve_target',return_value=('192.0.2.8','Wi-Fi/LAN')),patch('pedalbridge.server.stadium.identity',new=AsyncMock(return_value=DEVICE)),patch('pedalbridge.server.verified_usb_peers',new=AsyncMock(return_value=[('fe80::1%usb0',DEVICE)])),patch('pedalbridge.server.route_interface',return_value='usb0'),patch('pedalbridge.server.usb_interfaces',return_value={'usb0'}),patch('pedalbridge.server.usb_identity',return_value=DEVICE):
            await target.refresh();generation=target.generation
            await target.refresh()
        self.assertEqual(target.route,'USB');self.assertEqual(target.host,'fe80::1%usb0')
        self.assertEqual(target.generation,generation);self.assertFalse(target.matrix)

class LinuxMIDIResources(unittest.TestCase):
    def test_inspection_deletes_native_client_promptly(self):
        import types
        from unittest.mock import Mock
        from pedalbridge.midi import USBMIDI
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);product=root/'product';product.write_text('Helix Stadium')
            (root/'serial').write_text('synthetic-usb-id')
            midi=Mock();midi.get_ports.return_value=['Helix Stadium MIDI']
            module=types.SimpleNamespace(MidiOut=Mock(return_value=midi))
            with patch('pedalbridge.midi.Path.glob',return_value=[product]),patch.dict('sys.modules',{'rtmidi':module}):
                self.assertTrue(USBMIDI._linux_inspect()['online'])
            midi.close_port.assert_called_once();midi.delete.assert_called_once()
    def test_send_failure_still_deletes_native_client(self):
        import types
        from unittest.mock import Mock
        from pedalbridge.midi import USBMIDI
        midi=Mock();midi.send_message.side_effect=RuntimeError('synthetic send failure')
        with patch.object(USBMIDI,'_linux_inspect',return_value={'online':True,'device':DEVICE,'port':0}),patch.dict('sys.modules',{'rtmidi':types.SimpleNamespace(MidiOut=Mock(return_value=midi))}):
            with self.assertRaises(RuntimeError):USBMIDI()._linux_send(DEVICE,[[0xB0,11,100]])
        midi.close_port.assert_called_once();midi.delete.assert_called_once()

class ApplianceTests(NetworkTests):
    async def test_owner_connect_has_no_manual_pairing_and_takes_no_lease(self):
        self.bridge.local_pairing=True
        _,_,reply=await self.request('pair',token='')
        self.assertTrue(reply['ok']);self.assertEqual(reply['pin'],self.identity.pin);self.assertEqual(reply['token'],self.identity.token);self.assertIsNone(self.bridge.lease)
    async def test_automatic_connect_is_explicitly_enabled(self):
        _,_,reply=await self.request('pair',token='')
        self.assertFalse(reply['ok']);self.assertIsNone(self.bridge.lease)
    async def test_mac_settings_reports_both_pedals_without_network_commands(self):
        with patch('pedalbridge.server.platform.system',return_value='Darwin'):
            _,_,reply=await self.request('settings')
            self.assertEqual(reply['kind'],'mac');self.assertTrue(reply['stadium']['connected']);self.assertFalse(reply['quadCortex']['connected']);self.assertIsNone(self.bridge.lease)
            _,_,reply=await self.request('settings',action='connect',ssid='test',password='test12345');self.assertFalse(reply['ok'])
    async def test_restart_acknowledges_and_does_not_restart_machine(self):
        self.bridge.restart=AsyncMock()
        _,_,reply=await self.request('settings',action='restart');self.assertTrue(reply['restarting'])
        await asyncio.sleep(.01);self.bridge.restart.assert_awaited_once()

class AutomaticUSBFirst(unittest.IsolatedAsyncioTestCase):
    async def test_cold_usb_start_does_not_need_saved_wifi_or_any_wifi_probe(self):
        from pedalbridge.server import Target as RealTarget
        for host in (None,'unreachable.example.test'):
            target=RealTarget(host,midi=FakeMIDI())
            with patch('pedalbridge.server.usb_interfaces',return_value={'usb0'}),patch('pedalbridge.server.verified_usb_peers',new=AsyncMock(return_value=[('fe80::1%usb0',DEVICE)])),patch('pedalbridge.server.route_interface',return_value='usb0'),patch('pedalbridge.server.usb_identity',return_value=DEVICE),patch('pedalbridge.server.resolve_target',side_effect=AssertionError('Must not depend on Wi-Fi')),patch('pedalbridge.server.stadium.identity',new=AsyncMock(return_value=DEVICE)):
                await target.refresh();await target.refresh()
            self.assertEqual(target.route,'USB');self.assertTrue(target.matrix);self.assertIsNone(target.error)
    async def test_ambiguous_usb_pedals_are_not_guessed(self):
        from pedalbridge.server import Target as RealTarget
        target=RealTarget(None)
        with patch('pedalbridge.server.verified_usb_peers',new=AsyncMock(return_value=[('fe80::1%usb0',DEVICE),('fe80::2%usb1','b'*64)])),patch('pedalbridge.server.route_interface',side_effect=lambda h:h.split('%')[1]),patch('pedalbridge.server.usb_identity',side_effect=lambda i:i):
            self.assertIsNone(await target.usb_peer(None,{'usb0','usb1'}))
