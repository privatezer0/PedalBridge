"""Serialized editor engine shared by the local iPad USB host and legacy preview."""
import math,os,sys,threading,time,subprocess,pathlib,collections,hashlib,base64,json
ROOT=pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0,str(ROOT/'third_party/pyquadcortex'))
from pyquadcortex import protocol
from pyquadcortex.protocol import profiles,targets,values
from pyquadcortex.protocol.support import Support
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.model import normalize,catalog_view
from pedalbridge.official_editor import running_editor
from pedalbridge.qc_engine import editor_features,advanced_features

class MoveRejected(ValueError):
 pass

class Backend:
 def __init__(self,private,connector=None,trace_enabled=False,priority_owner=None):
  self.priority_owner=priority_owner
  self.trace_enabled=trace_enabled;self.history_reset=0
  self.mode_revision=0;self.refreshed_at=0;self.frame_counts=collections.Counter();self.frame_events=collections.deque(maxlen=128);self.performance={"mode":None,"gigView":None,"tuner":None};self.events=collections.deque(maxlen=96);self.event_lock=threading.Lock();self.connector=connector or protocol.connect;self.private=private;self.lock=threading.RLock();self.snapshot={'connected':False,'transport':'bridge','message':'Connecting to Quad Cortex over USB…','rows':[]};self.q=None;self.catalog=[];self.folders={};self.capture_folders={};self.folder_lock=threading.Lock();self.position=None;self.scene=0;self.changed=threading.Event();self.selected=None;self.revision=0;self.running=True;self.tuner_active=False
  self.worker=threading.Thread(target=self.run,daemon=True);self.worker.start()
 def prepare_transport(self,transport):transport.add_listener(self.listen)
 def observe_frame(self,frame):
  if not self.trace_enabled:return
  # Private bounded inbound trace, including types the upstream registry skips.
  summary={'type':int(frame.message_type),'time':time.time(),'encrypted':bool(frame.encrypted),'bytes':len(frame.payload),'sha256':hashlib.sha256(frame.payload).hexdigest()}
  if not frame.encrypted and len(frame.payload)<=65536:summary['payload']=base64.b64encode(frame.payload).decode()
  with self.event_lock:self.frame_counts[int(frame.message_type)]+=1;self.frame_events.append(summary)
 def listen(self,m):
  # Bounded private research metadata; no blocking I/O on the HID receive thread.
  if self.trace_enabled:
   raw=m.SerializeToString();summary={'type':type(m).__name__,'time':time.time(),'action':int(getattr(m,'action',-1)),'fields':[f.name for f,_ in m.ListFields()],'sha256':hashlib.sha256(raw).hexdigest()}
   if isinstance(m,pa.GridModelMeterMessage):summary.update(row=int(m.row),column=int(m.column),payload=base64.b64encode(raw).decode())
   with self.event_lock:
    if not self.events or self.events[-1]['sha256']!=summary['sha256'] or self.events[-1]['type']!=summary['type']:self.events.append(summary)
  with self.event_lock:
   if isinstance(m,pa.ModeMessage) and m.HasField('mode'):self.performance['mode']=int(m.mode);self.mode_revision+=1
   if isinstance(m,pa.ShowGigViewMessage):self.performance['gigView']=bool(m.show)
   if isinstance(m,pa.ShowTunerMessage):self.performance['tuner']=bool(m.show)
  # Unsolicited pedal save/load starts a new journal boundary even if the tone
  # bytes are identical. Correlated inspection replies cannot clear history.
  if not getattr(m,'request_id',0):
   if isinstance(m,pa.SetlistPositionMessage) and m.action==pa.MessageAction.UPDATE:self.history_reset+=1
   if isinstance(m,pa.RecallPresetMessage) and m.reason==pa.RecallPresetReason.SAVE:self.history_reset+=1
  # No blocking calls on the HID receive thread.
  if isinstance(m,pa.FileMessage) and m.folder.key:
   f=m.folder
   if not f.is_cloud:
    copy=pa.FolderInfo();copy.CopyFrom(f);del copy.files[:]
    with self.folder_lock:self.capture_folders[f.key]=copy
   entry=dict(key=f.key,name=f.name or f.key.split('/')[-1],factory=f.is_factory,entries=[dict(index=e.index,name=e.name,key=e.key,instrument=int(e.instrument)) for e in f.files if e.name])
   with self.folder_lock:self.folders[f.key.rstrip('/')]=entry
  elif isinstance(m,pa.SceneMessage) and m.HasField('selected_scene'):self.scene=m.selected_scene;self.changed.set()
  elif isinstance(m,(pa.GridMessage,pa.RecallPresetMessage,pa.SetlistPositionMessage,pa.PresetDirtyMessage)):self.changed.set()
 def priority_state(self):
  if running_editor('qc'):
   return dict(connected=False,transport='bridge',rows=[],officialEditor=True,message='Another editor is using Quad Cortex. Close any other editors on this system or other devices connected to the pedal, then tap OK to reconnect. Interrupted edits will not be resent.')
  owner=getattr(self,'priority_owner',None)
  if owner and owner():
   return dict(connected=False,transport='bridge',rows=[],directEditor=True,message='Another editor is using Quad Cortex. Close any other editors on this system or other devices connected to the pedal, then tap OK to reconnect. Interrupted edits will not be resent.')
  return None
 def run(self):
  while self.running:
   try:
    priority=self.priority_state()
    if priority:
     with self.lock:self.snapshot=priority
     time.sleep(.25);continue
    with self.event_lock:self.performance={'mode':None,'gigView':None,'tuner':None};self.mode_revision=0
    self.selected=None;self.capture_folders={};self.capture_folder_scan_at=-1000
    self.q=self.connector(profile=profiles.QuadCortex41,support=Support.EXPERIMENTAL,before_handshake=self.prepare_transport,initial_file_listing=True)
    with self.lock:
     self.edit_history=editor_features.History();self.clipboard=None;self.calibration_session=None;self.file_stage=None;self.ir_stage=None;self.ir_device=None;self.library_batch=None;self.capture_cache=None
     version=self.q.version();self.firmware=version.zenos_git_hash;self.history_device=hashlib.sha256(str(version.device_serial_number).encode()).hexdigest()
     self.midi_settings=self.q.settings()
     if self.performance['mode'] is None:
      try:
       mode=self.q.mode(timeout=2)
       with self.event_lock:self.performance['mode']=int(mode.mode)
      except TimeoutError:pass
     if version.device_type!=pa.VersionMessage.QC or self.firmware != '4.1.1':raise RuntimeError('This firmware has not been checked for CortexPad. Editing is disabled.')
     from pedalbridge.qc_engine.library_features import targeted_presets
     import functools
     self.q.list_presets=functools.partial(targeted_presets,self.q)
     p=self.q.read_current_preset();self.private.mkdir(parents=True,exist_ok=True,mode=0o700);self.private.chmod(0o700)
     stamp=str(time.time_ns());backup=self.private/('live-before-'+stamp+'.preset');backup.write_bytes(p.SerializeToString());backup.chmod(0o600)
     self.catalog=catalog_view(self.q.catalog);self.refresh(p)
    while self.running:
     priority=self.priority_state()
     if priority:
      # Finish any in-flight command/readback before publishing suspension.
      with self.lock:self.snapshot=priority
      break
     time.sleep(.15)
     if self.running and time.monotonic()-self.refreshed_at>.4:
      with self.lock:self.refresh()
   except Exception as error:
    guidance=getattr(error,'user_message',None)
    self.snapshot={'connected':False,'transport':'bridge','rows':[],'message':guidance or 'Quad Cortex unavailable. Check the USB cable and close any other editors using this pedal, then tap OK to reconnect.','connectionGuidance':bool(guidance)}
   finally:
    with self.lock:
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
  with self.event_lock:s.update(self.performance)
  self.refreshed_at=time.monotonic();self.revision+=1;self.snapshot=s;self.preset=p;self.snapshot.update(advanced_features.decorate(self))
  if not getattr(self,"editing_feature",False):editor_features.history(self).sync(self)
  self.snapshot.update(editor_features.history(self).view())
 @staticmethod
 def model_signature(model):
  clone=type(model)();clone.CopyFrom(model);clone.ClearField('column')
  # Dynamic combo-box lists enumerate upstream blocks. The pedal rescales their
  # normalized values when a block moves; compare the selected stable meaning.
  for param in clone.params:
   choices=list(param.dynamic_steps);metadata=list(param.dynamic_metadata)
   if not choices:continue
   if len(choices)<2 or metadata and len(metadata)!=len(choices):raise ValueError('Incomplete dynamic parameter options')
   for value in param.param_values:
    if value.WhichOneof('value')!='float_value' or not math.isfinite(value.float_value):raise ValueError('Unknown dynamic parameter value')
    index=round(value.float_value*(len(choices)-1))
    if not 0<=index<len(choices) or abs(value.float_value-index/(len(choices)-1))>0.00005:raise ValueError('Unrecognized dynamic choice')
    value.string_value=json.dumps([choices[index],metadata[index] if metadata else None],separators=(',',':'))
   param.ClearField('dynamic_steps');param.ClearField('dynamic_metadata');param.ClearField('dynamic_icons')
  return clone.SerializeToString(deterministic=True)
 @classmethod
 def model_signatures(cls,preset):return collections.Counter(cls.model_signature(m) for row in preset.chains for m in row.models if m.hash)
 @staticmethod
 def model_at(preset,row,col):
  for ri,chain in enumerate(preset.chains):
   if (chain.row if chain.HasField('row') else ri)!=row:continue
   for ci,model in enumerate(chain.models):
    if (model.column if model.HasField('column') else ci)==col:return model
  return None
 def confirm_move(self,before_models,origin,destination,source_signature,target_signature,expected_stomps):
  deadline=time.monotonic()+2
  while True:
   self.refresh();moved=self.model_at(self.preset,*destination);vacated=self.model_at(self.preset,*origin)
   source_ok=(vacated is not None and self.model_signature(vacated)==target_signature) if target_signature else not getattr(vacated,'hash',0)
   if moved is not None and self.model_signature(moved)==source_signature and source_ok and self.model_signatures(self.preset)==before_models and sorted((v.row,v.column,v.footswitch) for v in protocol.stomp_assignments(self.preset))==expected_stomps:return
   if time.monotonic()>=deadline:raise RuntimeError('Block move could not be confirmed; no move was retried or saved.')
   time.sleep(.05)
 def cell(self,b):
  row=int(b['row']);col=int(b['col'])
  if not 0<=row<4 or not 0<=col<8:raise ValueError('Invalid grid cell.')
  model=self.model_at(self.preset,row,col);return targets.Block(row,col,model.hash if model else 0)
 def command(self,b,*,fresh_context=False):
  with self.lock:
   priority=self.priority_state()
   if priority:raise editor_features.FeatureRejected(priority['message'])
   h=editor_features.history(self)
   if getattr(self,'preset',None) is not None:h.sync(self)
   from pedalbridge.qc_engine.edit_history import State,PRESET_EDITS
   before=State.capture(self) if getattr(self,'preset',None) is not None else None
   self._history_before=None;action=b.get('action')
   if h.blocked and action in PRESET_EDITS:raise editor_features.FeatureRejected('An earlier edit was not confirmed. Refresh and review the pedal before editing.')
   self.editing_feature=True
   try:result=self._command(b,fresh_context=fresh_context)
   except editor_features.FeatureRejected:raise
   except Exception:
    h.invalidate();raise
   finally:self.editing_feature=False
   if getattr(self,'preset',None) is not None:
    before=self._history_before or before;after=State.capture(self)
    if action in ('save','recall','presetFileImport') or action=='refresh' and h.blocked or h.scope!=h._scope(self) or str(action).startswith('library') and before.preset().name!=after.preset().name:h.checkpoint(self)
    elif action not in ('undo','redo'):
     h.was_dirty=self.snapshot.get('dirty');h.record(before,after,action)
    if isinstance(result,dict) and 'rows' in result:result={**result,**h.view()};self.snapshot.update(h.view())
   return result
 def _command(self,b,*,fresh_context=False):
  with self.lock:
   if not self.snapshot.get('connected'):raise RuntimeError(self.snapshot.get('message','Quad Cortex is disconnected.'))
   action=b.get('action')
   if not fresh_context and (action in ['parameter','bypass','model','remove','move','assign','capture','routing','save','recall'] or action in editor_features.ACTIONS-{'globalEQ','physicalIO','clipboard','performanceInfo','libraryBatchPreview','libraryBatchState','libraryBatchCancel','libraryBrowse','calibrationState','looperState','librarySpecial','libraryLocate','captureLibrary','captureFolders','irLibrary','twoTrackState','presetExport','presetFileBegin','presetFileChunk','presetFilePreview','presetFileCancel','irFileBegin','irFileChunk','irFilePreview','irFileCancel','irFileExport'}):
    context=b.get('context') or {};actual=self.q.loaded_position(timeout=5)
    if context.get('folder','').rstrip('/')!=actual.folder_key.rstrip('/') or context.get('position')!=actual.position:raise ValueError('The pedal changed presets. Refresh before editing.')
    self.position=actual;self.preset=self.q.read_current_preset(timeout=8)
    if action in editor_features.ACTIONS-{'globalEQ','physicalIO','clipboard','performanceInfo','libraryBatchPreview','libraryBatchState','libraryBatchCancel','libraryBrowse','calibrationState','looperState','librarySpecial','libraryLocate','captureLibrary','captureFolders','irLibrary','twoTrackState','presetExport','presetFileBegin','presetFileChunk','presetFilePreview','presetFileCancel','irFileBegin','irFileChunk','irFilePreview','irFileCancel','irFileExport'}:
     self.refresh(self.preset)
     if context.get('scene')!=self.scene:raise editor_features.FeatureRejected('The pedal changed scenes. Refresh before editing.')

   from pedalbridge.qc_engine.edit_history import State
   if getattr(self,'preset',None) is not None:
    editor_features.history(self).sync(self);self._history_before=State.capture(self)
   if type(b.get('row')) is int and type(b.get('col')) is int and action not in ('remove','model','select'):
    guarded=self.model_at(self.preset,b['row'],b['col'])
    if guarded is not None and guarded.hash==27002:raise editor_features.FeatureRejected('This hidden 2-Track model is not supported on the current firmware. No control was sent.')
   if action in editor_features.ACTIONS:return editor_features.command(self,b)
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
    dynamic=protocol.param_options(self.preset,cell,param.index) or list(param.options)
    if dynamic:
     if value!=int(value) or not 0<=int(value)<len(dynamic):raise ValueError('Choose a valid dynamic option.')
     self.q.set_param_option(cell,param.index,int(value))
    else:self.q.set_param(cell,param.index,values.Real(value))
   elif action=='bypass':self.q.set_bypass(self.cell(b),bool(b['bypassed']))
   elif action=='model':
    cell=self.cell(b);model=int(b['model'])
    if not any(m['id']==model for m in self.catalog):raise ValueError('That model is not in the visible device catalog.')
    self.q.set_block(targets.Block(cell.row,cell.column,model))
   elif action=='remove':self.q.remove_block(self.cell(b))
   elif action=='move':
    to_row=b.get('toRow');to_col=b.get('toCol')
    if type(to_row) is not int or type(to_col) is not int or not 0<=to_row<4 or not 0<=to_col<8:raise ValueError('Invalid move destination.')
    source=self.cell(b);destination=targets.Block(to_row,to_col)
    if (source.row,source.column)==(to_row,to_col):return self.snapshot
    source_model=self.model_at(self.preset,source.row,source.column)
    if source_model is None or not source_model.hash:raise ValueError('Choose an occupied source block.')
    before_models=self.model_signatures(self.preset)
    source_signature=self.model_signature(source_model)
    target=self.model_at(self.preset,to_row,to_col)
    target_signature=self.model_signature(target) if target is not None and target.hash else None
    origin=(source.row,source.column);destination_key=(to_row,to_col)
    initial_stomps=sorted((v.row,v.column,v.footswitch) for v in protocol.stomp_assignments(self.preset))
    if target_signature and source.row!=to_row:
     # Firmware's mixed-drop exchange is row-local. Cross-row moves retain the
     # independently qualified empty-cell sequence; never send a destructive pair.
     rows=list(dict.fromkeys([to_row,source.row]))
     scratch=next((targets.Block(row,col) for row in rows for col in range(8)
       if (row,col)!=origin and not getattr(self.model_at(self.preset,row,col),'hash',0)),None)
     if scratch is None:raise MoveRejected('Exchanging between two different full rows needs an empty slot. Swaps within a full row work directly; no effects were changed.')
     expected_stomps=initial_stomps
     for start,end in [(destination,scratch),(source,destination),(scratch,source)]:
      expected_stomps=sorted((end.row,end.column,v) if (r,c)==(start.row,start.column) else (r,c,v) for r,c,v in expected_stomps)
      signature=self.model_signature(self.model_at(self.preset,start.row,start.column))
      self.q.move_block(start,end)
      self.confirm_move(before_models,(start.row,start.column),(end.row,end.column),signature,None,expected_stomps)
    else:
     expected_stomps=sorted((to_row,to_col,v) if (r,c)==origin else
       (source.row,source.column,v) if target_signature and (r,c)==destination_key else
       (r,c,v) for r,c,v in initial_stomps)
     if target_signature:
      # Native row-local exchange: only the dragged element is a drop.
      # Marking BOTH elements as drops replaces an effect. The displaced element
      # must have is_drop=False in the SAME frame. No scratch cell or recreation.
      message=pa.GridMoveMessage()
      for start,end,drop in [(origin,destination_key,True),(destination_key,origin,False)]:
       move=message.move.add();move.from_row,move.from_col=start;move.to_row,move.to_col=end;move.is_drop=drop
      self.q._t.send(message)
     else:self.q.move_block(source,destination)
     self.confirm_move(before_models,origin,destination_key,source_signature,target_signature,expected_stomps)
    self.selected={'row':to_row,'col':to_col};self.snapshot={**self.snapshot,'selected':self.selected};return self.snapshot
   elif action=='assign':self.q.set_stomp_assignment(self.cell(b),int(b['switch']))
   elif action=='capture':
    from pedalbridge.qc_engine.capture_library import command as assign_capture,records
    entry=next((e for e in records(self,True).files if e.key==b.get('key')),None)
    if entry is None:raise editor_features.FeatureRejected('Capture changed. Refresh the library.')
    return assign_capture(self,{**b,'action':'captureAssign','name':entry.name})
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
   elif action=='mode':
    mode=b.get('mode')
    if type(mode) is not int or mode not in (0,1,2):raise ValueError('Choose Preset, Scene or Stomp mode.')
    with self.event_lock:before=self.mode_revision;current=self.performance['mode']
    if current!=mode:
     self.q.set_mode(mode);until=time.monotonic()+1
     while time.monotonic()<until:
      with self.event_lock:confirmed=self.mode_revision>before and self.performance['mode']==mode
      if confirmed:break
      time.sleep(.01)
     if not confirmed:
      actual=self.q.mode(timeout=3)
      if int(actual.mode)!=mode:raise RuntimeError('The pedal did not confirm its mode. Nothing was retried.')
    with self.event_lock:self.performance['mode']=mode
   elif action=='gigView':
    if type(b.get('shown')) is not bool:raise ValueError('Choose whether to show Gig View.')
    self.q.set_gig_view(b['shown'])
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
  from pedalbridge.qc_engine.capture_library import library
  with self.lock:return library(self,{})['entries']
 def stop(self):
  self.running=False;self.changed.set()
  if self.tuner_active:
   try:self.midi('tuner',0)
   except Exception:pass
  # The worker closes HID on its owning thread after the in-flight readback.

