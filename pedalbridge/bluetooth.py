"""Linux BLE discovery + credit-based L2CAP streams to the fixed local relay.

No audio, client-selected proxy targets, radio/network changes, or write retries.
Optional dbus-next dependency is loaded only when this transport is started.
"""
import asyncio, ctypes, json, socket, ssl, struct, zlib

SERVICE='8dfb7000-24ea-4c52-b28c-684e04572ad1'
INFO='8dfb7001-24ea-4c52-b28c-684e04572ad1'
PATH='/com/pedalbridge/bluetooth'


def listen(psm=0x81):
    if not 0x80<=psm<=0xff:raise ValueError('Invalid dynamic LE PSM')
    sock=socket.socket(socket.AF_BLUETOOTH,socket.SOCK_SEQPACKET,socket.BTPROTO_L2CAP)
    try:
        # Match CoreBluetooth withEncryption:false. Linux defaults may request
        # encryption/bonding even though this owner-only service needs neither.
        sock.setsockopt(274,4,bytes((1,0))) # SOL_BLUETOOTH, BT_SECURITY_LOW
        # Python's portable Bluetooth address tuple omits LE address type.
        address=struct.pack('<HH6sHBx',socket.AF_BLUETOOTH,psm,b'\0'*6,0,1)
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.bind(sock.fileno(),address,len(address)):
            error=ctypes.get_errno();raise OSError(error,'Cannot bind BLE editor listener')
        sock.listen(12);sock.setblocking(False);return sock
    except BaseException:sock.close();raise


def metadata(psm,pin,name):
    return json.dumps(dict(protocol=2,psm=psm,pin=pin,name=name[:40]),separators=(',',':'),ensure_ascii=False).encode()

def advertising_name(name,pin):
    # Keep the existing fingerprint suffix used by Android reconnection. The
    # complete display name remains in INFO; this fits the legacy scan response.
    label=name.encode('utf-8')[:18].decode('utf-8','ignore').strip() or 'Pi'
    return label+' '+pin[:4]


HEADER=struct.Struct('>BII')
MAX_FRAME=16384

def encode_frame(kind,number,payload=b''):
    if kind==2 and len(payload)>=512:
        compressor=zlib.compressobj(level=1,wbits=-15)
        packed=struct.pack('>I',len(payload))+compressor.compress(payload)+compressor.flush()
        if len(packed)+16<len(payload):kind,payload=4,packed
    return HEADER.pack(kind,number,len(payload))+payload

def unpack_payload(kind,payload):
    if kind!=4:return payload
    if len(payload)<5:raise ValueError('Invalid compressed Bluetooth frame')
    expected=struct.unpack_from('>I',payload)[0]
    if not 1<=expected<=MAX_FRAME:raise ValueError('Invalid Bluetooth expanded size')
    decompressor=zlib.decompressobj(wbits=-15)
    result=decompressor.decompress(payload[4:],expected+1)
    if len(result)!=expected or not decompressor.eof or decompressor.unused_data or decompressor.unconsumed_tail:raise ValueError('Invalid compressed Bluetooth payload')
    return result

class Multiplexer:
    """One physical BLE link; independent bounded logical editor channels."""
    def __init__(self,receive,send,connect):
        self.receive=receive;self.send=send;self.connect=connect;self.channels={};self.write_lock=asyncio.Lock()
    async def frame(self,kind,number,payload=b''):
        async with self.write_lock:await self.send(encode_frame(kind,number,payload))
    async def channel(self,number,queue):
        writer=None;tasks=[]
        try:
            reader,writer=await self.connect()
            async def incoming():
                while True:
                    data=await queue.get()
                    if data is None:return
                    writer.write(data);await writer.drain()
            async def outgoing():
                while data:=await reader.read(MAX_FRAME):await self.frame(2,number,data)
            tasks=[asyncio.create_task(incoming()),asyncio.create_task(outgoing())]
            await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
        except Exception:pass
        finally:
            for task in tasks:task.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)
            if writer:writer.close()
            self.channels.pop(number,None)
            try:await self.frame(3,number)
            except Exception:pass
    async def run(self):
        buffer=bytearray()
        try:
            while data:=await self.receive():
                buffer.extend(data)
                while len(buffer)>=HEADER.size:
                    kind,number,size=HEADER.unpack_from(buffer)
                    if kind not in (1,2,3,4) or not number or size>MAX_FRAME or (kind in (1,3) and size):raise ValueError('Invalid Bluetooth stream frame')
                    if len(buffer)<HEADER.size+size:break
                    payload=bytes(buffer[HEADER.size:HEADER.size+size]);del buffer[:HEADER.size+size]
                    if kind==1:
                        if number in self.channels or len(self.channels)>=12:raise ValueError('Bluetooth channel limit')
                        queue=asyncio.Queue(maxsize=256);task=asyncio.create_task(self.channel(number,queue));self.channels[number]=(queue,task)
                    elif kind in (2,4):
                        payload=unpack_payload(kind,payload)
                        state=self.channels.get(number)
                        if state is None:continue # Late data for a channel already closed.
                        try:state[0].put_nowait(payload)
                        except asyncio.QueueFull:state[1].cancel()
                    else:
                        state=self.channels.get(number)
                        if state:state[1].cancel()
        finally:
            tasks=[v[1] for v in self.channels.values()]
            for task in tasks:task.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)
            self.channels.clear()

async def relay(peer,host,port,tls):
    loop=asyncio.get_running_loop()
    try:
        mtu=int.from_bytes(peer.getsockopt(274,12,2),'little')
        if not 23<=mtu<=65535:raise ValueError('Invalid Bluetooth MTU')
        async def receive():return await loop.sock_recv(peer,65535)
        async def send(data):
            for offset in range(0,len(data),mtu):await loop.sock_sendall(peer,data[offset:offset+mtu])
        async def connect():return await asyncio.wait_for(asyncio.open_connection(host,port,ssl=tls,server_hostname='localhost'),5)
        await Multiplexer(receive,send,connect).run()
    finally:peer.close()


class BluetoothServer:
    def __init__(self,identity,port,name='PedalBridge',psm=0x81):
        self.identity=identity;self.port=port;self.name=name;self.psm=psm
        self.bus=None;self.sock=None;self.task=None;self.clients=set();self.available=False
    async def start(self):
        from dbus_next.aio import MessageBus
        from dbus_next import BusType,Variant
        from dbus_next.service import ServiceInterface,method,dbus_property,PropertyAccess
        value=metadata(self.psm,self.identity.pin,self.name)
        class Objects(ServiceInterface):
            def __init__(self):super().__init__('org.freedesktop.DBus.ObjectManager')
            @method()
            def GetManagedObjects(self)->'a{oa{sa{sv}}}':
                return {PATH+'/service':{'org.bluez.GattService1':{'UUID':Variant('s',SERVICE),'Primary':Variant('b',True),'Includes':Variant('ao',[])}},PATH+'/service/info':{'org.bluez.GattCharacteristic1':{'UUID':Variant('s',INFO),'Service':Variant('o',PATH+'/service'),'Flags':Variant('as',['read'])}}}
        class Service(ServiceInterface):
            def __init__(self):super().__init__('org.bluez.GattService1')
            @dbus_property(access=PropertyAccess.READ)
            def UUID(self)->'s':return SERVICE
            @dbus_property(access=PropertyAccess.READ)
            def Primary(self)->'b':return True
        class Info(ServiceInterface):
            def __init__(self):super().__init__('org.bluez.GattCharacteristic1')
            @dbus_property(access=PropertyAccess.READ)
            def UUID(self)->'s':return INFO
            @dbus_property(access=PropertyAccess.READ)
            def Service(self)->'o':return PATH+'/service'
            @dbus_property(access=PropertyAccess.READ)
            def Flags(self)->'as':return ['read']
            @method()
            def ReadValue(self,options:'a{sv}')->'ay':
                offset=options.get('offset');return value[offset.value if offset else 0:]
        class Advertisement(ServiceInterface):
            def __init__(self):super().__init__('org.bluez.LEAdvertisement1')
            @dbus_property(access=PropertyAccess.READ)
            def Type(self)->'s':return 'peripheral'
            @dbus_property(access=PropertyAccess.READ)
            def Discoverable(self)->'b':return True
            @dbus_property(access=PropertyAccess.READ)
            def ServiceUUIDs(self)->'as':return [SERVICE]
            @dbus_property(access=PropertyAccess.READ)
            def LocalName(self)->'s':return advertising_name(self_name,self_pin)
            @method()
            def Release(self):pass
        self_pin=self.identity.pin
        self_name=self.name
        self.sock=listen(self.psm)
        try:
            self.bus=await MessageBus(bus_type=BusType.SYSTEM).connect()
            for path,interface in [(PATH,Objects()),(PATH+'/service',Service()),(PATH+'/service/info',Info()),(PATH+'/advertisement',Advertisement())]:self.bus.export(path,interface)
            dbus=self.bus.get_proxy_object('org.freedesktop.DBus','/org/freedesktop/DBus',await self.bus.introspect('org.freedesktop.DBus','/org/freedesktop/DBus'))
            def owner_changed(name,old,new):
                if name=='org.bluez' and not new:self.available=False
            dbus.get_interface('org.freedesktop.DBus').on_name_owner_changed(owner_changed)
            root=self.bus.get_proxy_object('org.bluez','/',await self.bus.introspect('org.bluez','/'))
            objects=await root.get_interface('org.freedesktop.DBus.ObjectManager').call_get_managed_objects()
            adapters=[p for p,i in objects.items() if 'org.bluez.GattManager1' in i and 'org.bluez.LEAdvertisingManager1' in i]
            if len(adapters)!=1:raise RuntimeError('One Bluetooth adapter is required')
            adapter=self.bus.get_proxy_object('org.bluez',adapters[0],await self.bus.introspect('org.bluez',adapters[0]))
            if not objects[adapters[0]].get('org.bluez.Adapter1',{}).get('Powered',Variant('b',False)).value:
                await adapter.get_interface('org.freedesktop.DBus.Properties').call_set('org.bluez.Adapter1','Powered',Variant('b',True))
            await adapter.get_interface('org.bluez.GattManager1').call_register_application(PATH,{})
            await adapter.get_interface('org.bluez.LEAdvertisingManager1').call_register_advertisement(PATH+'/advertisement',{})
            self.available=True;self.task=asyncio.create_task(self.accept())
        except BaseException:await self.stop();raise
    async def accept(self):
        tls=ssl.create_default_context(cafile=str(self.identity.directory/'identity.pem'));tls.check_hostname=False
        loop=asyncio.get_running_loop()
        while True:
            peer,_=await loop.sock_accept(self.sock)
            if len(self.clients)>=12:peer.close();continue
            task=asyncio.create_task(relay(peer,'127.0.0.1',self.port,tls));self.clients.add(task)
            task.add_done_callback(self.completed)
    def completed(self,task):
        self.clients.discard(task)
        if not task.cancelled():task.exception() # Do not log private traffic/errors.
    async def stop(self):
        self.available=False
        if self.task:self.task.cancel()
        for task in self.clients:task.cancel()
        tasks=list(self.clients)+([self.task] if self.task else [])
        if tasks:await asyncio.gather(*tasks,return_exceptions=True)
        if self.sock:self.sock.close();self.sock=None
        if self.bus:self.bus.disconnect();self.bus=None
