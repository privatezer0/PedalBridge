"""Quad Cortex USB editor adapter. One physical HID target; no raw network USB API."""
import asyncio,hashlib,json,secrets,threading,time,subprocess,platform
from pathlib import Path
from .qc_engine.backend import Backend
from pyquadcortex import protocol
from pyquadcortex.protocol import session,framing

READS={'refresh','select','slots','midiSettings','io','tunerState'}
WRITES={'scene','parameter','bypass','model','remove','move','assign','capture','routing','save','recall','tap','tempo','tuner','mode','gigView'}
BLOCKS={'parameter','bypass','model','remove','move','assign','capture'}

def candidates():
    import hid
    return [d for d in hid.enumerate(0x152a,0x880a) if d.get('interface_number') in (-1,5) and d.get('usage_page')==1 and d.get('usage')==0]

def physical_key(d):
    return hashlib.sha256(bytes(d['path'])+b'\0'+str(d.get('serial_number') or '').encode()).hexdigest()

class QuadCortex:
    def __init__(self,directory,midi_helper=None,trace_enabled=False):
        self.midi_helper=midi_helper;self.lock=threading.RLock();self.device=None;self.physical=None;self.generation=secrets.token_hex(16);self.blocked=False;self.backend=Backend(Path(directory),connector=self.connect,trace_enabled=trace_enabled);self.backend.midi=self.midi
    def connect(self,**kwargs):
        found=candidates()
        if len(found)!=1:raise RuntimeError('Connect exactly one Quad Cortex USB editor interface')
        selected=found[0];physical=physical_key(selected)
        # Only this engine uses pyquadcortex in the helper. Bind its HID open to the
        # one enumerated interface, rather than the upstream VID/PID first match.
        def open_selected():
            import hid
            fresh=candidates()
            if len(fresh)!=1 or physical_key(fresh[0])!=physical:raise RuntimeError('Quad Cortex USB target changed')
            d=hid.device();d.open_path(selected['path']);return d
        callback=kwargs.get('before_handshake')
        def observed(transport):
            if not callback or not callback.__self__.trace_enabled:
                if callback:callback(transport)
                return
            handle=transport._handle_message
            def record(reports):
                try:callback.__self__.observe_frame(framing.decode_reports(reports))
                except Exception:pass
                handle(reports)
            transport._handle_message=record
            if callback:callback(transport)
        kwargs['before_handshake']=observed
        original=session.open_device;session.open_device=open_selected
        try:q=protocol.connect(**kwargs)
        finally:session.open_device=original
        try:
            version=q.version();serial=version.device_serial_number
            if not serial:raise RuntimeError('Quad Cortex identity unavailable')
            with self.lock:
                self.device=hashlib.sha256(serial.encode()).hexdigest();self.physical=physical;self.generation=secrets.token_hex(16);self.blocked=False
            return q
        except Exception:q.close();raise
    def status(self):
        with self.lock:
            connected=bool(self.backend.snapshot.get('connected'))
            try:
                import hid
                present=bool(hid.enumerate(0x152a,0x880a))
            except Exception:present=False
            return dict(connected=connected,usbPresent=connected or present,device=self.device,generation=self.generation,upstream='USB',message='Quad Cortex connected · USB' if connected else ('USB detected · editor unavailable' if present else 'Connect Quad Cortex USB to PedalBridge and close Cortex Control.'),blocked=self.blocked)
    def valid(self,device,generation):
        state=self.status()
        if not state['connected'] or device!=self.device or generation!=self.generation:raise ValueError('Quad Cortex connection changed. Reconnect before editing.')
    def validate_context(self,body):
        b=self.backend;c=body.get('context');s=b.snapshot;action=body.get('action')
        if not isinstance(c,dict) or c.get('folder')!=s.get('folder') or type(c.get('position')) is not int or c['position']!=s.get('position') or type(c.get('scene')) is not int or c['scene']!=s.get('scene'):raise ValueError('Quad Cortex preset or scene changed. Refresh before editing.')
        def cell(row,col):
            if type(row) is not int or type(col) is not int or not 0<=row<4 or not 0<=col<8:raise ValueError('Invalid grid cell')
            return next((v for r in s['rows'] for v in r['cells'] if v['row']==row and v['col']==col),None)
        if action in BLOCKS:
            block=cell(body.get('row'),body.get('col'))
            if c.get('model')!=(block or {}).get('id',0):raise ValueError('Selected block changed. Refresh before editing.')
            if action=='parameter':
                p=next((p for p in (block or {}).get('parameters',[]) if p['index']==body.get('index')),None)
                if not p or not p['editable'] or p.get('wire')!=c.get('value'):raise ValueError('Parameter changed. Refresh before editing.')
            if action=='move':
                target=cell(body.get('toRow'),body.get('toCol'))
                if c.get('targetModel')!=(target or {}).get('id',0):raise ValueError('Destination changed. Refresh before moving.')
    def request(self,action,body,device,generation):
        b=self.backend
        with b.lock:
            self.valid(device,generation)
            if action=='state':
                if time.monotonic()-b.refreshed_at>.2:b.refresh()
                return b.snapshot
            if action=='catalog':return b.catalog
            if action=='captures':return b.captures()
            if action!='command' or not isinstance(body,dict) or body.get('action') not in READS|WRITES:raise ValueError('Unsupported QCPad operation')
            op=body['action']
            if op=='refresh':
                result=b.command(body);self.blocked=False;return result
            if op in WRITES:
                if self.blocked and not (op=='tuner' and body.get('shown') is False):raise ValueError('An earlier edit is unconfirmed. Use Refresh and review the pedal before editing again.')
                fresh=candidates()
                if len(fresh)!=1 or physical_key(fresh[0])!=self.physical:raise ValueError('Quad Cortex USB identity changed')
                # The open HID handle is immutable and serial-verified at connection.
                # Re-enumeration plus generation guards prevent retargeting; another
                # Version request here only adds latency and cannot strengthen it.
                b.refresh();self.valid(device,generation)
                if not (op=='tuner' and body.get('shown') is False):self.validate_context(body)
                b.private.mkdir(parents=True,exist_ok=True,mode=0o700)
                data=b.preset.SerializeToString();path=b.private/('before-edit-'+str(time.time_ns())+'.preset');path.write_bytes(data);path.chmod(0o600)
            try:return b.command(body,fresh_context=op in WRITES)
            except Exception:
                if op in WRITES:self.blocked=True
                raise ValueError('Quad Cortex did not confirm the operation. Nothing was retried. Use Refresh before editing again.') from None
    def midi(self,action,value=1):
        if action not in ('tuner','tap') or type(value) is not int or value not in (0,1) :raise RuntimeError('Quad Cortex performance MIDI helper unavailable')
        found=candidates()
        if len(found)!=1 or physical_key(found[0])!=self.physical:raise RuntimeError('Quad Cortex USB identity changed')
        settings=self.backend.q.settings();channel=settings.midi_channel
        if not settings.midi_over_usb or type(channel) is not int or not 1<=channel<=16:raise RuntimeError('Enable Quad Cortex USB MIDI and choose its MIDI channel')
        if platform.system()=='Linux':
            from .linux_qc_midi import send
            send(found[0],action,channel,value);return
        if not self.midi_helper:raise RuntimeError('Quad Cortex performance MIDI helper unavailable')
        result=subprocess.run([str(self.midi_helper),action,str(channel),str(value)],capture_output=True,timeout=5)
        if result.returncode or result.stdout.strip()!=b'sent':raise RuntimeError('Matching Quad Cortex USB MIDI unavailable. Nothing was retried.')
    async def stop(self):await asyncio.to_thread(self.backend.stop)
