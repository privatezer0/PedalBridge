"""TLS stream bridge with one editor lease, bounded input and USB-only Matrix MIDI."""
import asyncio, hmac, ipaddress, json, re, secrets, socket, time, platform
from . import __version__
from . import stadium
from .official_editor import running_editor
from .helper_name import get_name,set_name
from .discovery import resolve_target,discover,verified_usb_peers,route_interface,usb_interfaces,usb_identity

MAX_LINE=8192
ORDER=[5,1,2,3,4,14,6,7,8,9,10,11,12,13,15,16,17,18,19]


def quick_ack(native_socket):
    """Linux: promptly ACK partial native replies so peer Nagle does not stall them."""
    option=getattr(socket,'TCP_QUICKACK',None)
    if native_socket is None or option is None:return
    try:native_socket.setsockopt(socket.IPPROTO_TCP,option,1)
    except OSError:pass  # Optional transport hint; closing sockets need no retry.


def integer(value,low,high):
    if type(value) is not int or not low<=value<=high:raise ValueError('Invalid Matrix value')
    return value


def matrix_packets(command,properties):
    """Only documented Matrix operations; no arbitrary MIDI packets/CCs."""
    output=integer(command.get('output'),1,3);kind=command.get('kind');channel=integer(command.get('channel'),1,16)
    keys=['global.midi.matrix.ch.'+s for s in ['qtr','xlr','phones']]
    channels=[properties.get(k) for k in keys];global_channel=properties.get('global.midi.channel');control=properties.get('global.midi.bcchannel')
    if not properties.get('global.midi.over.usb.c'):raise ValueError('Enable Stadium USB-C MIDI')
    if kind=='panel':
        if channel!=global_channel or channel in channels or channel==control:raise ValueError('Stadium screen MIDI channel changed')
        return [[0xB0+channel-1,9,output+6]]
    if len(set(channels))!=3 or any(type(c) is not int or not 1<=c<=16 or c in (global_channel,control) for c in channels) or channel!=channels[output-1]:raise ValueError('Stadium Matrix MIDI channels changed')
    if kind=='clearSolos':return [[0xB0+channel-1,103,127]]
    if kind!='strip':raise ValueError('Unsupported Matrix operation')
    source=integer(command.get('source'),1,19);field=command.get('field');value=integer(command.get('value'),0,127)
    if source not in ORDER or source==16 or field not in ('vol_','pan_','mute','solo'):raise ValueError('Unsupported Matrix strip')
    if field in ('mute','solo') and value!=127:raise ValueError('Switch commands require a press')
    cc=11+ORDER.index(source)+{'vol_':0,'pan_':23,'mute':46,'solo':69}[field]
    press=[0xB0+channel-1,cc,value]
    return [press,[press[0],cc,0]] if field=='solo' else [press]


class Target:
    def __init__(self,host,port=2001,mode='automatic',midi=None):
        self.configured_host=host;self.port=port;self.mode=mode;self.midi=midi;self.host=None;self.route=None;self.device=None;self.generation=secrets.token_hex(16);self.matrix=False;self.error='Finding Stadium';self.official_editor=False;self.lock=asyncio.Lock();self.usb_host=None;self.usb_device=None;self.usb_checked=0;self.health_error=None;self.health_failures=0;self.last_health_failure=None;self.wifi_checked=0
    async def usb_peer(self,expected,interfaces):
        # Only physical Stadium USB interfaces and existing neighbor entries.
        # Home Wi-Fi is never needed to verify this editor route.
        if self.usb_host and await asyncio.to_thread(route_interface,self.usb_host) in interfaces:
            try:
                device=await stadium.identity(self.usb_host,self.port)
                if expected is None or device==expected:return self.usb_host,device
            except Exception:pass
            self.usb_host=None
        if time.monotonic()-self.usb_checked<5:return None
        self.usb_checked=time.monotonic()
        candidates={}
        for host,device in await verified_usb_peers(self.port):
            if expected is not None and device!=expected:continue
            interface=await asyncio.to_thread(route_interface,host)
            if interface not in interfaces:continue
            physical=await asyncio.to_thread(usb_identity,interface)
            if physical:candidates.setdefault((device,physical),(host,device))
        # Multiple addresses of one physical pedal are fine; two pedals are not.
        return next(iter(candidates.values())) if len(candidates)==1 else None
    async def refresh(self):
        async with self.lock:
            if running_editor('stadium'):
                if self.host or self.matrix:self.generation=secrets.token_hex(16)
                self.host=None;self.matrix=False
                self.official_editor=True
                self.error='Another editor is using Stadium. Close any other editors on this system or other devices connected to the pedal, then tap OK to reconnect. Interrupted edits will not be resent.'
                return
            self.official_editor=False
            try:
                interfaces=await asyncio.to_thread(usb_interfaces)
                verified=await self.usb_peer(self.device,interfaces) if self.mode!='wifi' and interfaces else None
                if verified:
                    host,device=verified;route='USB'
                else:
                    try:
                        if not self.configured_host:raise ValueError('No saved Stadium')
                        host,route=await asyncio.to_thread(resolve_target,self.configured_host,self.mode)
                        device=await stadium.identity(host,self.port)
                    except Exception:
                        if self.mode=='usb' or time.monotonic()-self.wifi_checked<10:raise
                        self.wifi_checked=time.monotonic()
                        rows=await asyncio.to_thread(discover,2)
                        choices={(r['host'],r['port']) for r in rows if r.get('route')!='USB'}
                        matches=[]
                        for candidate,port in choices:
                            if port!=self.port:continue
                            try:identity=await stadium.identity(candidate,port)
                            except Exception:continue
                            if self.device is None or identity==self.device:matches.append((candidate,identity))
                        if len(matches)!=1:raise ValueError('Choose one available Stadium')
                        host,device=matches[0];route='Wi-Fi/LAN';self.configured_host=host
                    if route=='USB':verified=(host,device)
                try:usb=await self.midi.inspect() if self.midi else {}
                except Exception:usb={}
                # Forced Wi-Fi may still use a separately verified USB MIDI leg.
                if verified is None and interfaces and usb.get('online') is True:
                    verified=await self.usb_peer(device,interfaces)
                interface=await asyncio.to_thread(route_interface,verified[0]) if verified else None
                physical=await asyncio.to_thread(usb_identity,interface) if interface else None
                matrix=usb.get('online') is True and verified is not None and verified[1]==device and physical is not None and usb.get('device')==physical
                usb_device=usb.get('device') if matrix else None
                self.usb_host=verified[0] if verified is not None and verified[1]==device and physical is not None else None
                if self.usb_host and self.mode=='automatic':host,route=self.usb_host,'USB'
                changed=(host,route,device,matrix,usb_device)!=(self.host,self.route,self.device,self.matrix,self.usb_device)
                self.usb_device=usb_device
                self.host,self.route,self.device,self.matrix=host,route,device,matrix;self.error=None;self.health_error=None
                if changed:self.generation=secrets.token_hex(16)
            except Exception as error:
                self.health_error=type(error).__name__;self.health_failures+=1;self.last_health_failure=self.health_error
                if self.host or self.matrix:self.generation=secrets.token_hex(16)
                self.host=None;self.matrix=False;self.error='Stadium is unavailable. Check Remote Access and its USB/Wi-Fi connection.'
    def status(self):
        return {'protocol':1,'version':__version__,'connected':self.host is not None,'device':self.device,'generation':self.generation,'upstream':self.route,'matrix':self.matrix,'officialEditor':self.official_editor, 'message':self.error or ('Stadium connected · '+self.route),'healthError':self.health_error,'healthFailures':self.health_failures,'lastHealthFailure':self.last_health_failure}


class Bridge:
    def __init__(self,identity,target,quad=None,local_pairing=False,dashboard=False):
        self.local_pairing=local_pairing;self.dashboard=dashboard;self.dashboard_lock=asyncio.Lock()
        self.identity=identity;self.target=target;self.quad=quad;self.qc_writer=None;self.lease=None;self.channels={};self.writers=set();self.lock=asyncio.Lock();self.midi_lock=asyncio.Lock();self.server=None;self.monitor=None;self.count=0;self.last_activity=time.monotonic();self.last_disconnect=None;self.disconnect_counts={}
    async def start(self,host='0.0.0.0',port=8765):
        await self.target.refresh()
        self.server=await asyncio.start_server(self.handle,host,port,ssl=self.identity.tls,ssl_handshake_timeout=5,limit=65536)
        self.monitor=asyncio.create_task(self.watch());return self.server.sockets[0].getsockname()[1]
    async def stop(self):
        if self.monitor:self.monitor.cancel()
        if self.server:self.server.close();await self.server.wait_closed()
        await self.invalidate()
        if self.qc_writer:self.qc_writer.close()
        if self.quad:await self.quad.stop()
        if self.monitor:
            try:await self.monitor
            except asyncio.CancelledError:pass
        if getattr(self.target,'midi',None) and hasattr(self.target.midi,'close'):
            async with self.midi_lock:await self.target.midi.close()
    async def invalidate(self,owner=None,reason='closed'):
        async with self.lock:
            if owner is not None and owner not in self.writers:return
            if self.lease:
                self.last_disconnect=reason
                self.disconnect_counts[reason]=self.disconnect_counts.get(reason,0)+1
            for writer in list(self.writers):writer.close()
            self.writers.clear();self.channels={};self.lease=None
    async def refresh_target(self):
        # A live Wi-Fi editor already owns two connected TCP streams. Opening a
        # fresh native identity client every second competes with its requests
        # and can turn an unrelated probe timeout into a forced disconnect.
        # Still detect newly attached USB for automatic route/Matrix changes.
        if not running_editor('stadium') and self.lease and self.target.host and not self.target.matrix and getattr(self.target,'mode',None)!='usb':
            try:usb=await self.target.midi.inspect() if self.target.midi else {}
            except Exception:usb={}
            if not usb.get('online'):return
        await self.target.refresh()
    async def watch(self):
        try:
            while True:
                generation=self.target.generation;await self.refresh_target()
                if self.target.generation!=generation:await self.invalidate(reason='target-changed')
                elif self.lease and time.monotonic()-self.last_activity>30:await self.invalidate(reason='editor-idle')
                await asyncio.sleep(1)
        except asyncio.CancelledError:pass
    async def line(self,reader):
        data=await asyncio.wait_for(reader.readline(),5)
        if not data or len(data)>MAX_LINE or not data.endswith(b'\n'):raise ValueError('Invalid bridge request')
        request=json.loads(data)
        if not isinstance(request,dict):raise ValueError('Invalid bridge request')
        return request
    async def reply(self,writer,value):
        writer.write(json.dumps(value,separators=(',',':')).encode()+b'\n');await asyncio.wait_for(writer.drain(),5)
    async def pipe(self,reader,writer,native_socket=None):
        while True:
            data=await reader.read(65536)
            if not data:return
            quick_ack(native_socket)
            self.last_activity=time.monotonic();writer.write(data);await asyncio.wait_for(writer.drain(),10)
    async def appliance_operation(self,payload,delay=0):
        if delay:await asyncio.sleep(delay)
        async with self.dashboard_lock:
            proc=await asyncio.create_subprocess_exec('sudo','-n','/usr/local/sbin/pedalbridge-tablet-settings',stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            try:output,_=await asyncio.wait_for(proc.communicate(payload),100)
            except BaseException:
                if proc.returncode is None:proc.kill();await proc.wait()
                raise
            if proc.returncode or len(output)>16384:raise ValueError('Could not apply appliance setting')
            value=json.loads(output)
            if not isinstance(value,dict) or 'error' in value:raise ValueError('Could not apply appliance setting')
            return value
    async def handle(self,reader,writer):
        self.count+=1;channel=None;lease=None;upstream=None;registered=False;disconnect_reason='stream-ended'
        try:
            if self.count>12:raise ValueError('Too many bridge connections')
            sock=writer.get_extra_info('socket')
            if sock:sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            request=await self.line(reader)
            if request.get('protocol')==1 and request.get('channel')=='pair':
                peer=writer.get_extra_info('peername')
                try:local=ipaddress.ip_address(peer[0].split('%')[0]).is_private
                except (ValueError,TypeError,IndexError):local=False
                if not self.local_pairing or not local:raise ValueError('Automatic connection is unavailable on this helper')
                await self.reply(writer,{'ok':True,'token':self.identity.token,'pin':self.identity.pin});return
            if request.get('protocol')!=1 or not isinstance(request.get('token'),str) or not hmac.compare_digest(request['token'],self.identity.token):raise ValueError('Pair with this PedalBridge first')
            channel=request.get('channel');lease=request.get('session')
            if channel=='qcstatus':
                if not self.quad:raise ValueError('Quad Cortex support is unavailable')
                await self.reply(writer,dict(ok=True,**self.quad.status()));return
            if channel=='qc':
                await self.qc_session(request,reader,writer);return
            if channel=='status':await self.reply(writer,dict(ok=True,**self.target.status()));return
            if channel=='settings':
                action=request.get('action','status')
                if action not in ('status','scan','connect','restart','dashboard','rename','sshSetup'):raise ValueError('Unsupported appliance setting')
                is_pi=platform.system()=='Linux'
                result={'ok':True,'kind':'pi' if is_pi else ('windows' if platform.system()=='Windows' else 'mac'),'name':get_name(self.identity),'stadium':self.target.status(),'quadCortex':self.quad.status() if self.quad else {'connected':False,'upstream':'USB'}}
                result['setupRequired']=bool(is_pi and __import__('pathlib').Path('/etc/pedalbridge-appliance-image').exists() and not (self.identity.directory/'helper-name.json').exists())
                if action=='rename':
                    if not is_pi:raise ValueError('Naming from the tablet is available on Raspberry Pi helpers.')
                    result['name']=set_name(self.identity,request.get('name'))
                    await self.reply(writer,dict(result,restarting=True))
                    if hasattr(self,'restart'):asyncio.create_task(self.restart())
                    return
                if action=='restart':
                    if not hasattr(self,'restart'):raise ValueError('Restart is unavailable on this helper')
                    await self.reply(writer,dict(result,restarting=True))
                    asyncio.create_task(self.restart());return
                if is_pi:
                    payload={'action':action}
                    if action=='connect':payload.update(ssid=request.get('ssid'),password=request.get('password',''))
                    if action=='connect' and 'country' in request:payload['country']=request['country']
                    if action=='dashboard':payload['enabled']=request.get('enabled')
                    if action=='sshSetup':payload.update(username=request.get('username'),sshPassword=request.get('sshPassword'))
                    encoded=json.dumps(payload).encode()
                    if len(encoded)>4096:raise ValueError('Appliance request too large')
                    result['network']=await self.appliance_operation(encoded)
                elif action!='status':raise ValueError('Manage networking in Windows Settings' if platform.system()=='Windows' else 'Manage Mac networking in macOS Settings')
                await self.reply(writer,result);return
            if channel=='dashboard':
                if not self.dashboard:raise ValueError('This helper has no troubleshooting dashboard')
                enabled=request.get('enabled')
                if enabled is not None and type(enabled) is not bool:raise ValueError('Invalid dashboard setting')
                action='status' if enabled is None else 'start' if enabled else 'stop'
                async with self.dashboard_lock:
                    proc=await asyncio.create_subprocess_exec('sudo','-n','/usr/local/sbin/pedalbridge-web-toggle',action,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
                    output,_=await asyncio.wait_for(proc.communicate(),15)
                    if proc.returncode:raise ValueError('Could not change troubleshooting dashboard')
                    state=json.loads(output)
                await self.reply(writer,{'ok':True,'enabled':state['enabled']});return

            if channel not in ('updates','commands','matrix','matrix-session','matrix-control') or not isinstance(lease,str) or not re.fullmatch(r'[A-Za-z0-9-]{16,64}',lease):raise ValueError('Invalid bridge channel')
            generation=self.target.generation
            if not self.target.host or request.get('device')!=self.target.device or request.get('generation')!=generation:raise ValueError('Stadium connection changed; reconnect before editing')
            if channel=='matrix-control':
                await self.matrix_control_session(request,reader,writer,lease,generation);return
            if channel=='matrix':
                async with self.midi_lock:
                    editor=bool(self.channels.get('commands') and self.channels.get('updates'))
                    if self.lease!=lease or not (editor or self.channels.get('matrix-session')) or not self.target.matrix:raise ValueError('USB Matrix is unavailable for this editor session')
                    usb=await self.target.midi.inspect()
                    if not usb.get('online') or usb.get('device')!=self.target.usb_device:raise ValueError('Matching USB Stadium disconnected')
                    properties=await stadium.midi_settings(self.target.host,self.target.port)
                    packets=matrix_packets(request.get('command',{}),properties)
                    if self.target.generation!=generation or self.lease!=lease or writer.is_closing() or reader.at_eof():raise ValueError('Stadium connection changed')
                    result=await self.target.midi.send(self.target.usb_device,packets)
                    if not result.get('sent'):raise ValueError('USB MIDI send was not accepted; nothing was retried')
                    await self.reply(writer,{'ok':True});return
            async with self.lock:
                if channel in ('updates','commands') and self.channels.get('matrix-session'):raise ValueError('Close the Hybrid Matrix session before opening full editor streams')
                if channel=='matrix-session' and (not self.target.matrix or self.channels):raise ValueError('A matching USB Stadium and an unused Matrix session are required')
                if self.lease not in (None,lease) or channel in self.channels:raise ValueError('Another tablet owns this Stadium; disconnect it first')
                self.last_activity=time.monotonic();self.lease=lease;self.channels[channel]=writer;self.writers.add(writer);registered=True
            if channel=='matrix-session':
                # Hybrid reserves only typed USB Matrix control. Native editing
                # travels directly over Wi-Fi; never open a second editor stream.
                await self.reply(writer,dict(ok=True,**self.target.status()))
                while generation==self.target.generation:
                    try:
                        data=await asyncio.wait_for(reader.read(1),5)
                        if not data:return
                        raise ValueError('Unexpected Matrix session data')
                    except asyncio.TimeoutError:
                        self.last_activity=time.monotonic();writer.write(b'\0');await writer.drain()
                return
            upstream_reader,upstream=await asyncio.wait_for(asyncio.open_connection(self.target.host,self.target.port+(channel=='commands')),5)
            native_socket=upstream.get_extra_info('socket')
            native_socket.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            quick_ack(native_socket)
            if generation!=self.target.generation:raise ValueError('Stadium connection changed')
            await self.reply(writer,dict(ok=True,**self.target.status()))
            tasks=[asyncio.create_task(self.pipe(reader,upstream)),asyncio.create_task(self.pipe(upstream_reader,writer,native_socket))]
            try:
                done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
                failed=next((task.exception() for task in done if not task.cancelled() and task.exception() is not None),None)
                if failed is not None:disconnect_reason=channel+'-transport-error'
                elif tasks[0] in done:disconnect_reason=channel+'-tablet-closed'
                else:disconnect_reason=channel+'-pedal-closed'
            finally:
                for task in tasks:task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)
        except (Exception,asyncio.CancelledError) as error:
            # No payloads, secrets, peer addresses or raw exception text are logged.
            if not writer.is_closing():
                message=str(error) if isinstance(error,ValueError) else 'PedalBridge connection ended; uncertain commands were not retried'
                try:await self.reply(writer,{'ok':False,'error':message})
                except Exception:pass
        finally:
            if upstream:upstream.close()
            if registered:
                # Either stream ending invalidates the whole editor lease. Stale
                # command sockets can never survive a subscriber/target change.
                await self.invalidate(owner=writer,reason=disconnect_reason)
            writer.close()
            try:await writer.wait_closed()
            except Exception:pass
            self.count-=1

    async def matrix_control_session(self,request,reader,writer,lease,generation):
        # The mixer owns this stream only while visible. Validate routing once;
        # each subsequent bounded typed command goes straight to the open MIDI port.
        owned=False
        def current():
            editor=bool(self.channels.get('commands') and self.channels.get('updates'))
            return self.lease==lease and generation==self.target.generation and self.target.matrix and bool(editor or self.channels.get('matrix-session'))
        try:
            async with self.midi_lock:
                if not current() or getattr(self,'matrix_control',None) is not None:raise ValueError('Matrix control is unavailable or already open')
                self.matrix_control=writer;self.writers.add(writer);owned=True
                properties=await stadium.midi_settings(self.target.host,self.target.port)
                # Validate all three output routes before accepting any controls.
                for output,key in enumerate(('qtr','xlr','phones'),1):
                    matrix_packets(dict(kind='clearSolos',output=output,channel=properties.get('global.midi.matrix.ch.'+key)),properties)
                await self.target.midi.open_matrix(self.target.usb_device)
                if not current():raise ValueError('Stadium connection changed')
                await self.reply(writer,{'ok':True,'stream':1})
            while current() and not writer.is_closing():
                try:data=await asyncio.wait_for(reader.readline(),5)
                except asyncio.TimeoutError:
                    writer.write(b'\0');await writer.drain();continue
                if not data:return
                if len(data)>MAX_LINE or not data.endswith(b'\n'):raise ValueError('Invalid Matrix command')
                command=json.loads(data)
                if not isinstance(command,dict):raise ValueError('Invalid Matrix command')
                packets=matrix_packets(command,properties)
                async with self.midi_lock:
                    if not current() or reader.at_eof():raise ValueError('Stadium connection changed')
                    result=await self.target.midi.send_matrix(self.target.usb_device,packets)
                    if not result.get('sent'):raise ValueError('Matrix send failed; nothing was retried')
                self.last_activity=time.monotonic()
        finally:
            if owned:
                async with self.midi_lock:
                    try:await self.target.midi.close_matrix()
                    finally:self.matrix_control=None;self.writers.discard(writer)

    async def qc_session(self,request,reader,writer):
        if not self.quad:raise ValueError('Quad Cortex support is unavailable')
        device=request.get('device');generation=request.get('generation')
        self.quad.valid(device,generation)
        async with self.lock:
            if self.qc_writer is not None:raise ValueError('Another tablet owns Quad Cortex; disconnect it first')
            self.qc_writer=writer
        try:
            await self.reply(writer,dict(ok=True,**self.quad.status()))
            previous=0;last_state=None;compact=request.get('compactState') is True
            while True:
                data=await asyncio.wait_for(reader.readline(),30)
                if not data:return
                if len(data)>65536 or not data.endswith(b'\n'):raise ValueError('Invalid QCPad request')
                value=json.loads(data)
                if not isinstance(value,dict) or type(value.get('id')) is not int or value['id']<=previous:raise ValueError('Invalid QCPad request identity')
                previous=value['id']
                self.quad.valid(device,generation)
                try:
                    result=await asyncio.to_thread(self.quad.request,value.get('action'),value.get('body',{}),device,generation)
                    if compact and isinstance(result,dict) and 'rows' in result:
                        snapshot=json.dumps({k:v for k,v in result.items() if k!='revision'},sort_keys=True,separators=(',',':'),allow_nan=False)
                        unchanged=value.get('action')=='state' and snapshot==last_state
                        last_state=snapshot
                        if unchanged:result={'_unchanged':True}
                    reply=dict(ok=True,id=value['id'],result=result)
                except ValueError as error:reply=dict(ok=False,id=value['id'],error=str(error))
                if len(json.dumps(reply,allow_nan=False).encode())>4*1024*1024:raise ValueError('Quad Cortex reply too large')
                await self.reply(writer,reply)
        finally:
            async with self.lock:
                if self.qc_writer is writer:self.qc_writer=None
