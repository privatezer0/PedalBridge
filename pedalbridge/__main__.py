import argparse, asyncio, json, os, platform, signal, socket, fcntl, secrets
from pathlib import Path
from .security import Identity,private_write
from .midi import USBMIDI
from .server import Bridge,Target
from .discovery import discover, advertised_addresses


def state_directory():
    if platform.system()=='Darwin':return Path.home()/'Library/Application Support/PedalBridge'
    return Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'pedalbridge'


async def persist_status(path,value):
    # Atomic/fsynced private IPC remains intact; SD I/O must not pause relaying.
    await asyncio.to_thread(private_write,path,json.dumps(value).encode())


async def run(args):
    args.state.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock_file=open(args.state/'server.lock','a+b');os.chmod(args.state/'server.lock',0o600)
    try:fcntl.flock(lock_file,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError("PedalBridge is already running for this configuration") from None
    identity=Identity(args.state)
    target=Target(args.stadium_host,args.stadium_port,args.route,USBMIDI(args.midi_helper))
    from .quad_cortex import QuadCortex
    quad=QuadCortex(args.state/'QuadCortex Backups',args.qc_midi_helper,trace_enabled=(args.state/'qc-ui-trace.enabled').is_file())
    bridge=Bridge(identity,target,quad);port=await bridge.start(args.bind,args.port)
    hostname=args.advertise_host or socket.gethostname().removesuffix('.local')+'.local'
    link=identity.link(hostname,port)
    # Status is private local IPC for the Mac app, never a public HTTP endpoint.
    stop=asyncio.Event();loop=asyncio.get_running_loop()
    for signum in (signal.SIGTERM,signal.SIGINT):loop.add_signal_handler(signum,stop.set)
    z=None
    try:
        from zeroconf import Zeroconf,ServiceInfo,IPVersion
        z=Zeroconf();info=ServiceInfo('_pedalbridge._tcp.local.','PedalBridge._pedalbridge._tcp.local.',port=port,properties={'version':'1',**({'dashboard':str(args.dashboard_port)} if args.dashboard_port else {})},server=hostname+'.',addresses=advertised_addresses())
        await asyncio.to_thread(z.register_service,info,allow_name_change=True)
    except Exception:
        if z:await asyncio.to_thread(z.close)
        z=None
    try:
        while not stop.is_set():
            if z:
                current=await asyncio.to_thread(advertised_addresses)
                if set(current)!=set(info.addresses_by_version(IPVersion.All)):
                    info.addresses=current
                    try:await asyncio.to_thread(z.update_service,info)
                    except Exception:pass
            if quad.backend.trace_enabled:
                with quad.backend.event_lock:events={'recent':list(quad.backend.events),'counts':dict(quad.backend.frame_counts),'frames':list(quad.backend.frame_events)}
                await persist_status(Path(args.state)/'qc-events-private.json',events)
            await persist_status(Path(args.state)/'status.json',dict(target.status(),listening=True,port=port,pairingLink=link,editorConnected=bridge.lease is not None,lastEditorDisconnect=bridge.last_disconnect,editorDisconnectCounts=bridge.disconnect_counts,quadCortex=quad.status(),qcEditorConnected=bridge.qc_writer is not None))
            try:await asyncio.wait_for(stop.wait(),1)
            except asyncio.TimeoutError:pass
    finally:
        await bridge.stop()
        if z:await asyncio.to_thread(z.close)
        await persist_status(Path(args.state)/'status.json',{'listening':False,'message':'PedalBridge stopped'})


def main():
    parser=argparse.ArgumentParser(description='PedalBridge — StadiumPad LAN/USB helper')
    parser.add_argument('--reset-pairing',action='store_true');parser.add_argument('--discover',action='store_true');parser.add_argument('--state',type=Path,default=state_directory());parser.add_argument('--stadium-host');parser.add_argument('--stadium-port',type=int,default=2001);parser.add_argument('--route',choices=['automatic','usb','wifi'],default='automatic');parser.add_argument('--bind',default='0.0.0.0');parser.add_argument('--port',type=int,default=8765);parser.add_argument('--advertise-host');parser.add_argument('--midi-helper',type=Path);parser.add_argument('--qc-midi-helper',type=Path)
    parser.add_argument('--dashboard-port',type=int,choices=range(1,65536),metavar='PORT')
    args=parser.parse_args()
    if args.discover:print(json.dumps(discover()));return
    if args.reset_pairing:
        args.state.mkdir(parents=True,exist_ok=True,mode=0o700)
        with open(args.state/'server.lock','a+b') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            private_write(args.state/'pairing.json',json.dumps({'token':secrets.token_urlsafe(32)}).encode())
        return
    if not 1<=args.port<=65535 or not 1<=args.stadium_port<=65534:parser.error('Invalid port')
    asyncio.run(run(args))


if __name__=='__main__':main()
