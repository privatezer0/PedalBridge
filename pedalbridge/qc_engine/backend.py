"""Serialized editor engine shared by the local iPad USB host and legacy preview."""
import math,os,sys,threading,time,subprocess,pathlib
ROOT=pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0,str(ROOT/'third_party/pyquadcortex'))
from pyquadcortex import protocol
from pyquadcortex.protocol import profiles,targets,values
from pyquadcortex.protocol.support import Support
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.model import normalize,catalog_view

class Backend:
 def __init__(self,private,connector=None):
  self.connector=connector or protocol.connect;self.private=private;self.lock=threading.RLock();self.snapshot={'connected':False,'transport':'bridge','message':'Connecting to Quad Cortex over USB…','rows':[]};self.q=None;self.catalog=[];self.folders={};self.folder_lock=threading.Lock();self.position=None;self.scene=0;self.changed=threading.Event();self.selected=None;self.revision=0;self.running=True;self.tuner_active=False
  threading.Thread(target=self.run,daemon=True).start()
 def listen(self,m):
  # No blocking calls on the HID receive thread.
  if isinstance(m,pa.FileMessage) and m.folder.key:
   f=m.folder
   entry=dict(key=f.key,name=f.name or f.key.split('/')[-1],factory=f.is_factory,entries=[dict(index=e.index,name=e.name,key=e.key) for e in f.files if e.name])
   with self.folder_lock:self.folders[f.key.rstrip('/')]=entry
  elif isinstance(m,pa.SceneMessage) and m.HasField('selected_scene'):self.scene=m.selected_scene;self.changed.set()
  elif isinstance(m,(pa.GridMessage,pa.RecallPresetMessage,pa.SetlistPositionMessage,pa.PresetDirtyMessage)):self.changed.set()
 def run(self):
  while self.running:
   try:
    self.q=self.connector(profile=profiles.QuadCortex41,support=Support.EXPERIMENTAL,before_handshake=lambda t:t.add_listener(self.listen),initial_file_listing=True)
    with self.lock:
     version=self.q.version();self.firmware=version.zenos_git_hash
     self.midi_settings=self.q.settings()
     if version.device_type!=pa.VersionMessage.QC or self.firmware != '4.1.1':raise RuntimeError('This firmware has not been checked for CortexPad. Editing is disabled.')
     p=self.q.read_current_preset();self.private.mkdir(parents=True,exist_ok=True,mode=0o700);self.private.chmod(0o700)
     stamp=str(time.time_ns());backup=self.private/('live-before-'+stamp+'.preset');backup.write_bytes(p.SerializeToString());backup.chmod(0o600)
     self.catalog=catalog_view(self.q.catalog);self.refresh(p)
    while self.running:
     time.sleep(.55)
     if self.running:
      with self.lock:self.refresh()
   except Exception:self.snapshot={'connected':False,'transport':'bridge','rows':[],'message':'Quad Cortex unavailable. Connect USB to PedalBridge and close Cortex Control; waiting…'}
   finally:
    if self.q:
     try:self.q.close()
     except Exception:pass
     self.q=None
   if self.running:time.sleep(2)
 def refresh(self,p=None):
  if p is None:p=self.q.read_current_preset(timeout=8)
  position=self.q.loaded_position(timeout=5);self.position=position;self.scene=int(self.q.active_scene(timeout=5))
  with self.folder_lock:folders=dict(self.folders)
  folder=folders.get(position.folder_key.rstrip('/'),{});name=next((e['name'] for e in folder.get('entries',[]) if e['index']==position.position),'')
  s=normalize(self.q,p,self.scene,name,position.position,position.folder_key);s.update(firmware=self.firmware,revision=self.revision+1,selected=self.selected,dirty=self.q.preset_dirty(timeout=5),directory=[f for f in folders.values() if '/presets' in f['key'].lower() or 'factory library' in f['name'].lower()])
  self.revision+=1;self.snapshot=s;self.preset=p
 def cell(self,b):
  row=int(b['row']);col=int(b['col'])
  if not 0<=row<4 or not 0<=col<8:raise ValueError('Invalid grid cell.')
  chain=self.preset.chains[row];m=chain.models[col];return targets.Block(row,col,m.hash)
 def command(self,b):
  with self.lock:
   if not self.snapshot.get('connected'):raise RuntimeError(self.snapshot.get('message','Quad Cortex is disconnected.'))
   action=b.get('action')
   if action in ['parameter','bypass','model','remove','move','assign','capture','routing','save','recall']:
    context=b.get('context') or {};actual=self.q.loaded_position(timeout=5)
    if context.get('folder','').rstrip('/')!=actual.folder_key.rstrip('/') or context.get('position')!=actual.position:raise ValueError('The pedal changed presets. Refresh before editing.')
    self.position=actual;self.preset=self.q.read_current_preset(timeout=8)

   if action=='refresh':self.refresh();return self.snapshot
   if action=='select':self.selected={'row':int(b['row']),'col':int(b['col'])};self.snapshot={**self.snapshot,'selected':self.selected};return self.snapshot
   if action=='scene':
    scene=int(b['scene']);assert 0<=scene<=7;self.q.switch_scene(scene)
   elif action=='parameter':
    cell=self.cell(b);spec=cell.wire_model(lambda:self.q.catalog);param=next(p for p in spec.parameters if p.index==int(b['index']))
    # Only actual numeric, visible model controls are writable from the UI.
    if param.hidden or param.type in ['string','meter','grMeter','empty']:raise ValueError('This parameter is read only.')
    value=float(b['value'])
    if not math.isfinite(value):raise ValueError('Invalid parameter value.')
    self.q.set_param(cell,param.index,values.Real(value))
   elif action=='bypass':self.q.set_bypass(self.cell(b),bool(b['bypassed']))
   elif action=='model':
    cell=self.cell(b);model=int(b['model'])
    if not any(m['id']==model for m in self.catalog):raise ValueError('That model is not in the visible device catalog.')
    self.q.set_block(targets.Block(cell.row,cell.column,model))
   elif action=='routing':
    row=int(b['row'])
    if not 0<=row<4:raise ValueError('Invalid row.')
    if 'input' in b:
     from pyquadcortex.protocol.enums import Input
     self.q.set_chain_input(row,Input(int(b['input'])))
    if 'output' in b:
     from pyquadcortex.protocol.enums import Output
     self.q.set_chain_output(row,Output(int(b['output'])))
   elif action=='remove':self.q.remove_block(self.cell(b))
   elif action=='move':self.q.move_block(self.cell(b),targets.Block(int(b['toRow']),int(b['toCol'])))
   elif action=='assign':self.q.set_stomp_assignment(self.cell(b),int(b['switch']))
   elif action=='capture':
    cell=self.cell(b)
    if cell.model_id not in [14000,14001,14002,14003]:self.q.set_block(targets.Block(cell.row,cell.column,14000));cell=targets.Block(cell.row,cell.column,14000)
    self.q.set_capture(cell,str(b['key']))
   elif action=='recall':
    key=str(b['folder']);position=int(b['position'])
    folder=self.folders.get(key.rstrip('/'))
    if not folder or not any(e['index']==position for e in folder['entries']):raise ValueError('Preset is not in the live directory.')
    if self.snapshot.get('dirty') and not b.get('discard'):raise ValueError('Confirm discarding unsaved changes before opening this preset.')
    self.q.recall_preset(key,position)
   elif action=='save':
    folder=str(b.get('folder',self.position.folder_key));position=int(b.get('position',self.position.position));name=str(b.get('name',self.snapshot.get('name',''))).strip()
    if not name or len(name)>60:raise ValueError('Preset name must be 1–60 characters.')
    # Explicit Save is scoped to this exact slot; Save As must target empty space.
    entries=self.q.list_presets(folder,include_empty=True);occupied=next((e.name for e in entries if e.index==position),'')
    current=folder.rstrip('/')==self.position.folder_key.rstrip('/') and position==self.position.position
    if occupied and not (current and b.get('overwrite') is True):raise ValueError('That slot is occupied. Choose an empty spare slot.')
    if self.position.is_factory and current:raise ValueError('Factory presets are read only; use Save As.')
    saved=self.q.save_current_preset(folder,position,name,confirm=True)
    if not saved:raise RuntimeError('Quad Cortex has not confirmed the saved preset. Refresh before retrying.')
   elif action=='midiSettings':return dict(channel=self.midi_settings.midi_channel,usb=self.midi_settings.midi_over_usb)
   elif action=='slots':return [dict(index=e.index,name=e.name) for e in self.q.list_presets(str(b['folder']),include_empty=True)]
   elif action=='tap':self.midi('tap')
   elif action=='tempo':self.q.set_param(targets.Tempo(),'TEMPO',values.Bpm(float(b['bpm'])))
   elif action=='tuner':
    self.midi('tuner',1 if b['shown'] else 0);self.tuner_active=bool(b['shown'])
   elif action=='mode':self.q.set_mode(int(b['mode']))
   elif action=='directory':
    fs=self.q.list_folders(seconds=12)
   elif action=='io':return self.io()
   elif action=='tunerState':
    from google.protobuf.json_format import MessageToDict
    return MessageToDict(self.q.tuner(),preserving_proto_field_name=True)
   else:raise ValueError('This operation is not available.')
   time.sleep(.12);self.refresh();return self.snapshot
 def midi(self,*args):
  binary=pathlib.Path(os.environ.get('CORTEXPAD_MIDI_HELPER',str(ROOT/'build/cortexpad-midi')))
  if not binary.exists():raise RuntimeError('The bridge MIDI helper is unavailable.')
  env=dict(os.environ);env['CORTEXPAD_MIDI_CHANNEL']=str(self.midi_settings.midi_channel or 1)
  result=subprocess.run([str(binary),*map(str,args)],capture_output=True,text=True,timeout=5,env=env)
  if result.returncode:raise RuntimeError(result.stderr.strip() or 'MIDI command failed.')
 def io(self):
  from google.protobuf.json_format import MessageToDict
  return MessageToDict(self.q.io_settings(),preserving_proto_field_name=True)
 def captures(self):
  with self.lock:return [dict(name=e.name,key=e.key) for e in self.q.captures()]
 def stop(self):
  self.running=False;self.changed.set()
  if self.tuner_active:
   try:self.midi('tuner',0)
   except Exception:pass
  if self.q:self.q.close()

