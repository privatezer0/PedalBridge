"""Quad Cortex USB editor adapter. One physical HID target; no raw network USB API."""
import asyncio,hashlib,json,secrets,threading,time,subprocess,platform
from pathlib import Path
from .qc_engine.backend import Backend,MoveRejected
from .local_usb import direct_usb_requested
from .qc_engine.editor_features import FeatureRejected
from pyquadcortex import protocol
from pyquadcortex.protocol import session,framing

READS={'irFileBegin','irFileChunk','irFilePreview','irFileCancel','irFileExport','libraryBatchPreview','libraryBatchState','libraryBatchCancel','twoTrackState','presetExport','presetFileBegin','presetFileChunk','presetFilePreview','presetFileCancel','captureFolders','captureLibrary','irLibrary','looperState','librarySpecial','libraryLocate','calibrationState','libraryBrowse','clipboard','copyBlock','performanceInfo','physicalIO','globalEQ','refresh','select','slots','midiSettings','io','tunerState'}
WRITES={'irFileImport','captureCreateFolder','captureMove','captureCopy','twoTrackControl','presetFileImport','captureAssign','irAssign','looperControl','libraryFavorite','calibrationStart','calibrationSave','libraryCreate','libraryDeleteFolder','libraryMove','libraryCopy','libraryRename','libraryBatchStep','libraryDelete','blockScene','pasteBlock','stompConfig','unassign','expressionBypass','tempoParameter','tempoBeat','physicalIOSet','globalEQSet','globalEQBypass','laneParameter','split','undo','redo','sceneLabel','sceneColor','sceneCopy','sceneSwap','sceneMode','expression','scene','parameter','bypass','model','remove','move','assign','capture','routing','save','recall','tap','tempo','tuner','mode','gigView'}
BLOCKS={'twoTrackControl','captureAssign','irAssign','looperControl','blockScene','pasteBlock','unassign','expressionBypass','sceneMode','expression','parameter','bypass','model','remove','move','assign','capture'}
EDITOR_DESCRIPTOR_SHA256='a740de15de7f1e690f28fce919d4cff7a3275c3d93e9424d4dd126aa59ea86cb'

def linux_editor_node(device,sysroot=Path('/sys')):
    # Some Linux hidapi builds omit top-level usage metadata. Validate the actual
    # QC interface ancestry and measured 128-byte input/output HID descriptor.
    import os,re
    raw=os.fsdecode(device.get('path',b''));name=Path(raw).name
    if device.get('interface_number')!=5:return False
    try:
        if re.fullmatch(r'/dev/hidraw\d+',raw):
            node=(sysroot/'class/hidraw'/name/'device').resolve(strict=True)
            interface=next(p for p in (node,*node.parents) if (p/'bInterfaceNumber').exists())
        elif re.fullmatch(r'\d+-\d+(?:\.\d+)*:\d+\.5',raw):
            # hidapi-libusb uses the sysfs USB topology instead of /dev/hidrawN.
            interface=(sysroot/'bus/usb/devices'/raw).resolve(strict=True)
            nodes=[p for p in interface.iterdir() if (p/'report_descriptor').is_file()]
            if len(nodes)!=1:return False
            node=nodes[0]
        else:return False
        descriptor=(node/'report_descriptor').read_bytes()
        physical=next(p for p in interface.parents if (p/'idVendor').exists())
        valid=((interface/'bInterfaceNumber').read_text().strip()=='05' and (interface/'bInterfaceClass').read_text().strip()=='03'
                and (physical/'idVendor').read_text().strip()=='152a' and (physical/'idProduct').read_text().strip()=='880a'
                and hashlib.sha256(descriptor).hexdigest()==EDITOR_DESCRIPTOR_SHA256)
        return node if valid else None
    except (OSError,StopIteration):return False

def linux_editor_interface(device,sysroot=Path('/sys')):
    return bool(linux_editor_node(device,sysroot))

def candidates():
    import hid
    return [d for d in hid.enumerate(0x152a,0x880a) if d.get('interface_number') in (-1,5) and
            ((d.get('usage_page')==1 and d.get('usage')==0) or
             (platform.system()=='Linux' and d.get('usage_page')==0 and d.get('usage')==0 and linux_editor_interface(d)))]

def physical_key(d):
    return hashlib.sha256(bytes(d['path'])+b'\0'+str(d.get('serial_number') or '').encode()).hexdigest()

class QuadCortex:
    def __init__(self,directory,midi_helper=None,trace_enabled=False):
        # Keep hidapi initialization on the long-lived host thread, not a short-lived worker.
        if platform.system()=='Darwin':candidates()
        self.midi_helper=midi_helper;self.lock=threading.RLock();self.device=None;self.physical=None;self.generation=secrets.token_hex(16);self.blocked=False;self.backend=Backend(Path(directory),connector=self.connect,trace_enabled=trace_enabled,priority_owner=direct_usb_requested);self.backend.midi=self.midi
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
            if platform.system()=='Linux':
                from .linux_qc_hid import LinuxHID
                node=linux_editor_node(fresh[0])
                paths=list((node/'hidraw').glob('hidraw*')) if node else []
                if len(paths)!=1:raise RuntimeError('Quad Cortex HID endpoint unavailable')
                return LinuxHID(Path('/dev')/paths[0].name)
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
            if self.backend.snapshot.get('officialEditor') or self.backend.snapshot.get('directEditor'):return dict(connected=False,usbPresent=present,device=self.device,generation=self.generation,upstream='USB',officialEditor=bool(self.backend.snapshot.get('officialEditor')),directEditor=bool(self.backend.snapshot.get('directEditor')),message=self.backend.snapshot['message'],blocked=True)
            return dict(connected=connected,usbPresent=connected or present,device=self.device,generation=self.generation,upstream='USB',message='Quad Cortex connected · USB' if connected else ('USB detected · editor unavailable' if present else 'Connect Quad Cortex by USB to PedalBridge and close any other editors using the pedal.'),blocked=self.blocked)
    def valid(self,device,generation):
        state=self.status()
        if state.get('officialEditor') or state.get('directEditor'):raise ValueError(state['message'])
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
            if action in ('parameter','sceneMode','expression'):
                p=next((p for p in (block or {}).get('parameters',[]) if p['index']==body.get('index')),None)
                if not p or not p['editable'] or p.get('wire')!=c.get('value'):raise ValueError('Parameter changed. Refresh before editing.')
                if action in ('sceneMode','expression') and any(p.get(k,False if k=='sceneMode' else 0)!=c.get(k) for k in ('sceneMode','expression','expressionMinimum','expressionMaximum')):raise ValueError('Parameter assignment changed. Refresh before editing.')
            if action=='move':
                target=cell(body.get('toRow'),body.get('toCol'))
                if c.get('targetModel')!=(target or {}).get('id',0):raise ValueError('Destination changed. Refresh before moving.')
    def request(self,action,body,device,generation):
        b=self.backend
        with b.lock:
            self.valid(device,generation)
            if action=='state':
                if time.monotonic()-b.refreshed_at>.2:b.refresh()
                return {**b.snapshot,'writesBlocked':self.blocked}
            if action=='catalog':return b.catalog
            if action=='captures':return b.captures()
            if action!='command' or not isinstance(body,dict) or body.get('action') not in READS|WRITES:raise ValueError('Unsupported QCPad operation')
            op=body['action']
            if op=='refresh':
                result=b.command(body);self.blocked=False;return {**result,'writesBlocked':False}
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
            try:
                result=b.command(body,fresh_context=op in WRITES)
                return {**result,'writesBlocked':self.blocked} if isinstance(result,dict) and 'rows' in result else result
            except (MoveRejected,FeatureRejected):
                raise
            except Exception as error:
                if op in WRITES:
                    self.blocked=True
                    # Private diagnostic: never include the request, token or preset.
                    from .security import private_write
                    try:private_write(b.private/'last-operation-error.json',json.dumps({'action':op,'type':type(error).__name__,'message':str(error)[:500],'time':time.time()}).encode())
                    except OSError:pass
                raise ValueError('Quad Cortex did not confirm the operation. Nothing was retried. Use Refresh before editing again.') from None
    def midi(self,action,value=1):
        from .qc_midi_controls import control
        control(action,value)
        found=candidates()
        if len(found)!=1 or physical_key(found[0])!=self.physical:raise RuntimeError('Quad Cortex USB identity changed')
        settings=self.backend.q.settings();channel=settings.midi_channel
        if not settings.midi_over_usb or type(channel) is not int or not 1<=channel<=16:raise RuntimeError('Enable Quad Cortex USB MIDI and choose its MIDI channel')
        if platform.system()=='Linux':
            from .linux_qc_midi import send
            send(found[0],action,channel,value);return
        if platform.system()=='Windows':
            from .windows_midi import send_qc
            send_qc(found[0],action,channel,value);return
        if not self.midi_helper:raise RuntimeError('Quad Cortex performance MIDI helper unavailable')
        result=subprocess.run([str(self.midi_helper),action,str(channel),str(value)],capture_output=True,timeout=5)
        if result.returncode or result.stdout.strip()!=b'sent':raise RuntimeError('Matching Quad Cortex USB MIDI unavailable. Nothing was retried.')
    async def stop(self):await asyncio.to_thread(self.backend.stop)
