import argparse, asyncio, json, os, platform, signal, socket, secrets, sys, time
from pathlib import Path
from .security import Identity,private_write
from .process_lock import lock_process
from .midi import USBMIDI
from .server import Bridge,Target
from .discovery import discover, advertised_addresses


def state_directory():
    if platform.system()=='Darwin':return Path.home()/'Library/Application Support/PedalBridge'
    if platform.system()=='Windows':return Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'PedalBridge/State'
    return Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'pedalbridge'


async def persist_status(path,value):
    # Atomic/fsynced private IPC remains intact; SD I/O must not pause relaying.
    await asyncio.to_thread(private_write,path,json.dumps(value).encode())


async def run(args):
    args.state.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock_file=lock_process(args.state/'server.lock')
    identity=Identity(args.state)
    target=Target(args.stadium_host,args.stadium_port,args.route,USBMIDI(args.midi_helper))
    from .quad_cortex import QuadCortex
    quad=QuadCortex(args.state/'QuadCortex Backups',args.qc_midi_helper,trace_enabled=(args.state/'qc-ui-trace.enabled').is_file())
    bridge=Bridge(identity,target,quad,local_pairing=args.local_pairing,dashboard=bool(args.dashboard_port));port=await bridge.start(args.bind,args.port)
    hostname=args.advertise_host or socket.gethostname().removesuffix('.local')+'.local'
    link=identity.link(hostname,port)
    # Status is private local IPC for the Mac app, never a public HTTP endpoint.
    stop=asyncio.Event();loop=asyncio.get_running_loop()
    for signum in (signal.SIGTERM,signal.SIGINT):
        try:loop.add_signal_handler(signum,stop.set)
        except NotImplementedError:signal.signal(signum,lambda *_:loop.call_soon_threadsafe(stop.set))
    bluetooth=None;bluetooth_error=None
    if args.bluetooth:
        try:
            from .bluetooth import BluetoothServer
            bluetooth=BluetoothServer(identity,port,socket.gethostname().split('.')[0]);await bluetooth.start()
        except Exception as error:
            bluetooth_error=type(error).__name__
            if bluetooth:await bluetooth.stop()
            bluetooth=None
    bluetooth_checked=time.monotonic()
    restart_requested=False
    async def restart():
        nonlocal restart_requested
        await asyncio.sleep(.3);restart_requested=True;stop.set()
    bridge.restart=restart
    z=None
    try:
        from zeroconf import Zeroconf,ServiceInfo,IPVersion
        z=Zeroconf()
        alias='pedalbridge-'+identity.pin[:12]+'.local.'
        friendly=socket.gethostname().split('.')[0][:24]
        name='PedalBridge '+friendly+' '+identity.pin[:6]+'._pedalbridge._tcp.local.'
        properties={'version':'1',**({'pair':'1','pin':identity.pin} if args.local_pairing else {}),**({'dashboard':str(args.dashboard_port)} if args.dashboard_port else {})}
        info=ServiceInfo('_pedalbridge._tcp.local.',name,port=port,properties=properties,server=alias,addresses=advertised_addresses())
        await asyncio.to_thread(z.register_service,info,allow_name_change=True)
    except Exception:
        if z:await asyncio.to_thread(z.close)
        z=None
    try:
        while not stop.is_set():
            if platform.system()=='Windows' and (args.state/'stop-request').exists():break
            if bluetooth and not bluetooth.available:await bluetooth.stop();bluetooth=None
            if args.bluetooth and bluetooth is None and time.monotonic()-bluetooth_checked>=5:
                bluetooth_checked=time.monotonic()
                try:
                    bluetooth=BluetoothServer(identity,port,socket.gethostname().split('.')[0]);await bluetooth.start();bluetooth_error=None
                except Exception as error:
                    bluetooth_error=type(error).__name__
                    if bluetooth:await bluetooth.stop()
                    bluetooth=None
            if z:
                current=await asyncio.to_thread(advertised_addresses)
                if set(current)!=set(info.addresses_by_version(IPVersion.All)):
                    info.addresses=current
                    try:await asyncio.to_thread(z.update_service,info)
                    except Exception:pass
            if quad.backend.trace_enabled:
                with quad.backend.event_lock:events={'recent':list(quad.backend.events),'counts':dict(quad.backend.frame_counts),'frames':list(quad.backend.frame_events)}
                await persist_status(Path(args.state)/'qc-events-private.json',events)
            await persist_status(Path(args.state)/'status.json',dict(target.status(),listening=True,port=port,pairingLink=link,bluetooth=bluetooth is not None,bluetoothError=bluetooth_error,editorConnected=bridge.lease is not None,lastEditorDisconnect=bridge.last_disconnect,editorDisconnectCounts=bridge.disconnect_counts,quadCortex=quad.status(),qcEditorConnected=bridge.qc_writer is not None))
            try:await asyncio.wait_for(stop.wait(),1)
            except asyncio.TimeoutError:pass
    finally:
        if bluetooth:await bluetooth.stop()
        await bridge.stop()
        if z:await asyncio.to_thread(z.close)
        await persist_status(Path(args.state)/'status.json',{'listening':False,'message':'PedalBridge stopped'})
    lock_file.close()
    return restart_requested


def main():
    parser=argparse.ArgumentParser(description='PedalBridge — StadiumPad LAN/USB helper')
    parser.add_argument('--bluetooth',action='store_true',help='Advertise Linux BLE editor transport');parser.add_argument('--local-pairing',action='store_true',help='Owner appliance: connect local tablets without copying a link');parser.add_argument('--reset-pairing',action='store_true');parser.add_argument('--discover',action='store_true');parser.add_argument('--state',type=Path,default=state_directory());parser.add_argument('--stadium-host');parser.add_argument('--stadium-port',type=int,default=2001);parser.add_argument('--route',choices=['automatic','usb','wifi'],default='automatic');parser.add_argument('--bind',default='0.0.0.0');parser.add_argument('--port',type=int,default=8765);parser.add_argument('--advertise-host');parser.add_argument('--midi-helper',type=Path);parser.add_argument('--qc-midi-helper',type=Path)
    parser.add_argument('--dashboard-port',type=int,choices=range(1,65536),metavar='PORT')
    args=parser.parse_args()
    if args.discover:print(json.dumps(discover()));return
    if args.reset_pairing:
        args.state.mkdir(parents=True,exist_ok=True,mode=0o700)
        with lock_process(args.state/'server.lock') as lock:
            private_write(args.state/'pairing.json',json.dumps({'token':secrets.token_urlsafe(32)}).encode())
        return
    if not 1<=args.port<=65535 or not 1<=args.stadium_port<=65534:parser.error('Invalid port')
    restart=asyncio.run(run(args))
    if platform.system()=='Windows':
        while restart:restart=asyncio.run(run(args))
        return
    if restart:
        command=[sys.executable,*sys.argv[1:]] if getattr(sys,'frozen',False) else [sys.executable,'-m','pedalbridge',*sys.argv[1:]]
        if getattr(sys,'frozen',False):
            os.environ['PYINSTALLER_RESET_ENVIRONMENT']='1'
            if platform.system()=='Windows':command.insert(1,'--server')
        os.execv(sys.executable,command)


if __name__=='__main__':main()
