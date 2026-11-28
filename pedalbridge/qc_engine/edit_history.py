"""Private, verified before/after history of the live preset, including structure.

No caller can supply a restoration payload. States come only from this engine's
native readback. The journal is scoped to the exact device and preset location;
none of these files are exported or sent to cloud services.
"""
import hashlib,json,os,time,zlib
from pathlib import Path
from dataclasses import dataclass
from pyquadcortex.protocol.proto import Preset_pb2 as bp
from pyquadcortex.protocol import targets,values

MAX_STATE=512*1024
PRESET_EDITS={'undo','redo','save','presetFileImport','parameter','bypass','model','remove','move','assign','capture','captureAssign','irAssign','sceneLabel','sceneColor','sceneCopy','sceneSwap','sceneMode','expression','routing','split','laneParameter','blockScene','pasteBlock','stompConfig','unassign','expressionBypass','tempo','tempoParameter','tempoBeat'}

def meaning(engine,preset):
 from pedalbridge.qc_engine.editor_features import fingerprint
 import types
 return fingerprint(types.SimpleNamespace(preset=preset,model_signature=engine.model_signature))

@dataclass(frozen=True)
class State:
 raw:bytes
 fingerprint:str
 scene:int=0
 @classmethod
 def capture(cls,engine):
  raw=engine.preset.SerializeToString(deterministic=True)
  if not raw or len(raw)>MAX_STATE:raise RuntimeError('Preset is too large for verified history.')
  return cls(raw,meaning(engine,engine.preset),int(engine.snapshot.get('scene',0)))
 def preset(self):return bp.BinaryPreset.FromString(self.raw)

class History:
 def __init__(self):
  self.undo=[];self.redo=[];self.current=None;self.scope=None;self.was_dirty=None
  self.blocked=False;self.storage=None;self.loaded=False;self.epoch=0;self.keys={}
 def _scope(self,engine):return (getattr(engine,'history_device','session'),engine.snapshot.get('folder'),engine.snapshot.get('position'))
 def _storage(self,engine):
  if self.storage is None and hasattr(engine,'private'):
   self.storage=Path(engine.private)/'Edit History';self.storage.mkdir(mode=0o700,parents=True,exist_ok=True);self.storage.chmod(0o700)
 def _blob(self,state):
  key=self.keys.get(state.raw)
  if key is None:
   key=hashlib.sha256(state.raw).hexdigest();path=self.storage/(key+'.state')
   if not path.exists():self._write(path,zlib.compress(state.raw,1))
   self.keys[state.raw]=key
  return dict(key=key,fingerprint=state.fingerprint,scene=state.scene)
 @staticmethod
 def _write(path,data):
  temp=path.with_suffix(path.suffix+'.tmp')
  with open(temp,'wb') as f:os.chmod(temp,0o600);f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(temp,path)
 def persist(self):
  if self.storage is None or self.current is None:return
  def entry(value):return [self._blob(value[0]),self._blob(value[1]),value[2]]
  data=dict(version=2,scope=self.scope,current=self._blob(self.current),undo=[entry(v) for v in self.undo],redo=[entry(v) for v in self.redo],blocked=self.blocked,dirty=self.was_dirty)
  self._write(self.storage/'history.json',json.dumps(data,separators=(',',':')).encode())
 def _restore(self,engine,actual):
  self.loaded=True
  if self.storage is None:return False
  path=self.storage/'history.json'
  if not path.exists() or path.stat().st_size>8*1024*1024:return False
  try:
   data=json.loads(path.read_text());assert data['version']==2 and tuple(data['scope'])==self._scope(engine)
   def state(v):
    key=v['key'];assert len(key)==64 and all(c in '0123456789abcdef' for c in key)
    path=self.storage/(key+'.state');assert path.stat().st_size<=MAX_STATE+65536
    decoder=zlib.decompressobj();raw=decoder.decompress(path.read_bytes(),MAX_STATE+1)
    assert decoder.eof and len(raw)<=MAX_STATE and hashlib.sha256(raw).hexdigest()==key
    scene=v['scene'];assert type(scene) is int and 0<=scene<8
    value=State(raw,meaning(engine,bp.BinaryPreset.FromString(raw)),scene);assert value.fingerprint==v['fingerprint'];self.keys[raw]=key;return value
   current=state(data['current']);assert current.fingerprint==actual.fingerprint
   # A clean device can have been saved/reloaded while the helper was offline.
   # Do not authorize an older cursor across that unobserved boundary.
   if engine.snapshot.get('dirty') is False and (data['undo'] or data['redo']):return False
   undo=[(state(v[0]),state(v[1]),str(v[2])) for v in data['undo']];redo=[(state(v[0]),state(v[1]),str(v[2])) for v in data['redo']]
   # A corrupt/discontinuous journal never authorizes a hardware restoration.
   for left,right in zip(undo,undo[1:]):assert left[1].fingerprint==right[0].fingerprint
   if undo:assert undo[-1][1].fingerprint==actual.fingerprint
   for left,right in zip(redo,redo[1:]):assert right[1].fingerprint==left[0].fingerprint
   if redo:assert redo[-1][0].fingerprint==actual.fingerprint
   self.scope=self._scope(engine);self.current=actual;self.undo=undo;self.redo=redo;self.blocked=bool(data['blocked']);self.was_dirty=engine.snapshot.get('dirty');self.epoch=getattr(engine,'history_reset',0);return True
  except (OSError,ValueError,KeyError,TypeError,AssertionError,zlib.error):return False
 def checkpoint(self,engine):
  self.current=State.capture(engine);self.scope=self._scope(engine);self.was_dirty=engine.snapshot.get('dirty');self.undo.clear();self.redo.clear();self.keys.clear();self.blocked=False;self.epoch=getattr(engine,'history_reset',0);self.persist()
 def sync(self,engine):
  self._storage(engine);actual=State.capture(engine);scope=self._scope(engine)
  if not self.loaded:
   self.loaded=True
   if self._restore(engine,actual):return
  if self.current is None or self.scope!=scope or self.epoch!=getattr(engine,'history_reset',0):self.checkpoint(engine);return
  if self.blocked:return
  # Clean can arrive late after a successful restoration. Only an observed
  # save/load epoch or a different clean preset establishes a new boundary.
  if engine.snapshot.get('dirty') is False and self.current.fingerprint!=actual.fingerprint:self.checkpoint(engine);return
  if self.current.fingerprint!=actual.fingerprint:
   self.record(self.current,actual,'pedal edit')
  self.was_dirty=engine.snapshot.get('dirty')
 def record(self,before,after,action):
  if self.current is not None and self.current.fingerprint!=before.fingerprint:raise RuntimeError('History changed before the edit could be recorded.')
  if before.fingerprint==after.fingerprint:self.current=after;return
  self.redo.clear();self.undo.append((before,after,action));self.current=after;self.blocked=False;self.persist()
 def view(self):
  return dict(canUndo=bool(self.undo) and not self.blocked,canRedo=bool(self.redo) and not self.blocked,undoCount=len(self.undo),redoCount=len(self.redo),historyToken=self.current.fingerprint if self.current else '')
 def invalidate(self):self.blocked=True;self.persist()

def restore(engine,action):
 from pedalbridge.qc_engine.editor_features import history,FeatureRejected
 h=history(engine);engine.refresh()
 if h.current is None:h.sync(engine)
 actual=State.capture(engine)
 if h.scope!=h._scope(engine) or h.current is None or actual.fingerprint!=h.current.fingerprint:raise FeatureRejected('The preset changed. Refresh before using history.')
 stack=h.undo if action=='undo' else h.redo
 if h.blocked or not stack:raise FeatureRejected('No verified edit is available to '+action+' before the last save/load.')
 entry=stack[-1];expected=entry[1] if action=='undo' else entry[0];target=entry[0] if action=='undo' else entry[1]
 if actual.fingerprint!=expected.fingerprint:raise FeatureRejected('History no longer matches this preset. Nothing was changed.')
 # Persist both endpoints BEFORE issuing any restoration; uncertain writes are
 # never retried and the cursor moves only after complete native readback.
 h.persist()
 try:
  if int(engine.snapshot.get('scene',0))!=target.scene:engine.q.switch_scene(target.scene)
  changed_scenes=apply(engine,target.preset())
  if changed_scenes:engine.q.switch_scene(target.scene)
  until=time.monotonic()+6
  while True:
   engine.refresh();actual=State.capture(engine)
   if h._scope(engine)!=h.scope:raise RuntimeError('The preset changed during restoration; no history step was accepted.')
   if actual.fingerprint==target.fingerprint and actual.scene==target.scene:break
   if time.monotonic()>until:raise RuntimeError('Quad Cortex did not confirm the complete '+action+'. Refresh before editing; nothing was retried.')
   time.sleep(.04)
 except Exception:h.invalidate();raise
 stack.pop();(h.redo if action=='undo' else h.undo).append(entry);h.current=actual;h.was_dirty=engine.snapshot.get('dirty');h.persist();engine.snapshot.update(h.view());return engine.snapshot

def indexed(items,key):return {getattr(x,key) if x.HasField(key) else n:x for n,x in enumerate(items)}
def signature(m):return m.SerializeToString(deterministic=True) if m is not None else b''
def keyed(message):
 for ri,row in enumerate(message.chains):
  row.row=ri if not row.HasField('row') else row.row
  for ci,model in enumerate(row.models):
   model.column=ci if not model.HasField('column') else model.column
   for pi,p in enumerate(model.params):p.index=pi if not p.HasField('index') else p.index
  for container in ('input_control','output_control','mixer','combined_splitter'):
   for model in getattr(row,container):
    for pi,param in enumerate(model.params):param.index=pi if not param.HasField('index') else param.index
 for model in message.tempoProgramData:
  for pi,param in enumerate(model.params):param.index=pi if not param.HasField('index') else param.index
 for ri,row in enumerate(message.bypass):
  row.row=ri if not row.HasField('row') else row.row
  for ci,col in enumerate(row.colBypass):col.column=ci if not col.HasField('column') else col.column
 return message

def apply(engine,target):
 current=engine.preset;epoch=getattr(engine,'history_reset',0)
 class BoundNative:
  def __getattr__(self,name):
   value=getattr(engine.q,name)
   if not callable(value):return value
   def call(*args,**kwargs):
    if getattr(engine,'history_reset',0)!=epoch:raise RuntimeError('The pedal saved or loaded during restoration. No further control was sent.')
    return value(*args,**kwargs)
   return call
 q=BoundNative();changed_scenes=False;reallocated=set();old=indexed(current.chains,'row');new=indexed(target.chains,'row')
 # Build/validate the complete plan before the first delete. Never touch the
 # deliberately disabled two-track model through a history side door.
 from pedalbridge.qc_engine.editor_features import FeatureRejected
 for row in set(old)|set(new):
  left=indexed(old[row].models,'column') if row in old else {};right=indexed(new[row].models,'column') if row in new else {}
  for col in set(left)|set(right):
   if 27002 in (getattr(left.get(col),'hash',0),getattr(right.get(col),'hash',0)) and signature(left.get(col))!=signature(right.get(col)):
    raise FeatureRejected('2-Track Looper remains disabled; history did not send a control.')

 # Resolve existing Capture references before any destructive grid operation.
 # Loading a Capture resets its controls, so its settings must be restored only
 # after the native reference is confirmed, never in the load message itself.
 from pedalbridge.qc_engine.capture_library import reference,records
 captures={}
 for row,chain in new.items():
  prior=indexed(old[row].models,'column') if row in old else {}
  for col,model in indexed(chain.models,'column').items():
   previous=prior.get(col)
   if model.hash not in (14000,14001) or not reference(model):continue
   if getattr(previous,'hash',0)==model.hash and reference(previous)==reference(model):continue
   entries=records(engine,True).files;wanted=reference(model)
   entry=next((v for v in entries if v.key+v.name==wanted and {'1':14000,'2':14001}.get(v.version)==model.hash),None)
   if entry is None:raise FeatureRejected('A Capture required by this history step is no longer available. Nothing was changed.')
   captures[(row,col)]=entry
 # Free absent/replaced cells first, including full-row swaps, before allocating
 # replacements. This prevents transient duplicate DSP/physical-port use.
 for row,chain in old.items():
  dest=indexed(new[row].models,'column') if row in new else {}
  for col,model in indexed(chain.models,'column').items():
   if model.hash and model.hash!=getattr(dest.get(col),'hash',0):q.remove_block(targets.Block(row,col,model.hash))
 # Restore each changed model through its keyed native container. New/replaced
 # models are first allocated with the measured placement primitive.
 oldb=indexed(current.bypass,'row');newb=indexed(target.bypass,'row')
 for row,chain in new.items():
  prior=indexed(old[row].models,'column') if row in old else {}
  for col,model in indexed(chain.models,'column').items():
   if not model.hash:continue
   previous=prior.get(col)
   oldcb=indexed(oldb[row].colBypass,'column').get(col) if row in oldb else None
   cb=indexed(newb[row].colBypass,'column').get(col) if row in newb else None
   if signature(model)==signature(previous) and signature(cb)==signature(oldcb):continue
   if getattr(previous,'hash',0)!=model.hash:q.set_block(targets.Block(row,col,model.hash));reallocated.add((row,col))
   if (row,col) in captures:
    q.set_capture(targets.Block(row,col),captures[(row,col)]);until=time.monotonic()+5
    while True:
     engine.refresh()
     if reference(engine.model_at(engine.preset,row,col))==reference(model):break
     if time.monotonic()>until:raise RuntimeError('Capture load did not confirm; no history control was retried.')
     time.sleep(.04)
   message=bp.BinaryPreset();restored=message.chains.add(row=row).models.add();restored.CopyFrom(model)
   if model.hash in (14000,14001):
    restored.ClearField('hash');del restored.params[:]
    for i,param in enumerate(model.params):
     index=param.index if param.HasField('index') else i
     if index!=5:restored.params.add().CopyFrom(param);restored.params[-1].index=index

   message.chains[0].models[0].column=col
   if cb is not None:message.bypass.add(row=row).colBypass.add().CopyFrom(cb);message.bypass[0].colBypass[0].column=col
   q.write_preset(keyed(message))
  before=old.get(row)
  # Restore changed control parameters through their measured address classes.
  # In particular Splitter readback's hash10004 is not a writable address, and
  # a whole readback model can contain derived/read-only fields.
  for field,kind in [('input_control',targets.LaneInput),('output_control',targets.LaneOutput),('mixer',targets.Mixer),('combined_splitter',targets.Splitter)]:
   original=getattr(before,field) if before is not None else [];desired=getattr(chain,field)
   if not desired:continue
   old_params=indexed(original[0].params,'index') if original else {};target_control=kind(row)
   for index,param in indexed(desired[0].params,'index').items():
    prior=old_params.get(index)
    if signature(prior)==signature(param):continue
    if prior is not None and prior.scene_mode!=param.scene_mode:q.set_param_scene_mode(target_control,index,param.scene_mode)
    if prior is not None and (prior.expression,prior.expression_min,prior.expression_max)!=(param.expression,param.expression_min,param.expression_max):
     if param.expression:q.set_expression(target_control,index,pedal=param.expression,minimum=values.Encoded(param.expression_min),maximum=values.Encoded(param.expression_max))
     else:q.clear_expression(target_control,index)
    for scene,value in enumerate(param.param_values):
     old_value=prior.param_values[min(scene,len(prior.param_values)-1)] if prior is not None and prior.param_values else None
     if signature(value)==signature(old_value):continue
     encoded=values.Encoded(value.float_value) if value.WhichOneof('value')=='float_value' else value.string_value
     if param.scene_mode:q.set_param(target_control,index,encoded,scene=scene,promote=False);changed_scenes=True
     else:q.set_param(target_control,index,encoded);break
 # Restore native assignment records, including fields unknown to older schemas.
 def assignments(p):return {(v.row,v.column):v for v in p.stomp_mode_assignments}
 previous=assignments(current);dest=assignments(target)
 for cell in previous.keys()|dest.keys():
  if signature(previous.get(cell))==signature(dest.get(cell)) and cell not in reallocated:continue
  q.clear_stomp_assignment(targets.Block(*cell))
  if cell in dest:
   message=bp.BinaryPreset();message.stomp_mode_assignments.add().CopyFrom(dest[cell]);q.write_preset(keyed(message))
 for field,single in [('stomp_labels',False),('single_stomp_labels',True)]:
  a=getattr(current,field);z=getattr(target,field)
  for switch in set(a)|set(z):
   if a.get(switch,'')!=z.get(switch,'') or (reallocated and switch in z):q.set_stomp_label(switch,z.get(switch,''),single=single)
 for switch in set(current.stomp_is_momentary)|set(target.stomp_is_momentary):
  if current.stomp_is_momentary.get(switch,False)!=target.stomp_is_momentary.get(switch,False) or (reallocated and target.stomp_is_momentary.get(switch,False)):q.set_stomp_momentary(switch,target.stomp_is_momentary.get(switch,False))
 if target.tempoProgramData:
  old_params=indexed(current.tempoProgramData[0].params,'index') if current.tempoProgramData else {};desired=indexed(target.tempoProgramData[0].params,'index')
  time_signature=6 in desired and signature(old_params.get(6))!=signature(desired[6])
  # A time-signature update re-lays the beat accents out. Apply its single native
  # value first, then every captured beat (including unchanged beats), never the
  # whole readback Tempo model with eight values for a single-value control.
  for index in ([6] if 6 in desired else [])+[i for i in desired if i!=6]:
   param=desired[index]
   if not param.param_values or signature(old_params.get(index))==signature(param) and not (time_signature and 10<=index<=22):continue
   value=param.param_values[0];encoded=values.Encoded(value.float_value) if value.WhichOneof('value')=='float_value' else value.string_value
   q.set_param(targets.Tempo(),index,encoded)
 # Explicit controls handle removal of a branch and metadata outside Grid updates.
 for row,chain in new.items():
  before=old.get(row)
  if before is None or before.in_portid!=chain.in_portid:q.set_chain_input(row,chain.in_portid)
  if before is None or before.out_portid!=chain.out_portid:q.set_chain_output(row,chain.out_portid)
  def branch(c):return (c.split_control_points[0].split,c.split_control_points[0].mix) if c and c.split_control_points else (-1,-1)
  if row%2==0 and branch(before)!=branch(chain):q.set_split(row,*branch(chain))
 for i in range(max(len(current.scene_labels),len(target.scene_labels))):
  before=current.scene_labels[i] if i<len(current.scene_labels) else '';after=target.scene_labels[i] if i<len(target.scene_labels) else ''
  if before!=after:q.set_scene_label(i,after or None)
 for i in range(max(len(current.scene_colors),len(target.scene_colors))):
  before=current.scene_colors[i] if i<len(current.scene_colors) else 0;after=target.scene_colors[i] if i<len(target.scene_colors) else 0
  if before!=after:q.set_scene_color(i,after)

 return changed_scenes
