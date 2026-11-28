"""Checked local editing additions. No raw payload or arbitrary target API."""
import hashlib,json,math,time,re
from pyquadcortex.protocol import values

class FeatureRejected(ValueError):pass

ACTIONS={'captureFolders','captureCreateFolder','captureMove','captureCopy','captureLibrary','captureAssign','undo','redo','sceneLabel','sceneColor','sceneCopy','sceneSwap','sceneMode','expression','laneParameter','split','routing','globalEQ','globalEQSet','globalEQBypass','physicalIO','physicalIOSet','blockScene','copyBlock','pasteBlock','clipboard','stompConfig','unassign','expressionBypass','performanceInfo','tempoParameter','tempoBeat','libraryBatchPreview','libraryBatchState','libraryBatchCancel','libraryBrowse','libraryCreate','libraryDeleteFolder','libraryMove','libraryCopy','libraryRename','libraryBatchStep','libraryDelete','calibrationState','calibrationStart','calibrationSave','looperState','looperControl','librarySpecial','libraryLocate','libraryFavorite','irLibrary','irAssign','irFileBegin','irFileChunk','irFilePreview','irFileCancel','irFileImport','irFileExport','twoTrackState','twoTrackControl','presetExport','presetFileBegin','presetFileChunk','presetFilePreview','presetFileCancel','presetFileImport'}
ATOMIC={'parameter','bypass','sceneMode','expression'}

def fingerprint(engine):
 p=engine.preset;root=type(p)();root.CopyFrom(p)
 for key in ('chains','hash','date','created_version','modified_version','model_update_notifications','layout_code_1','layout_code_2','recompile_code_1','recompile_code_2'):root.ClearField(key)
 rows=[]
 for ri,row in enumerate(p.chains):
  r=row.row if row.HasField('row') else ri;c=type(row)();c.CopyFrom(row);c.ClearField('models');c.ClearField('row')
  models=[]
  for ci,m in enumerate(row.models):
   if not m.hash:continue
   try:signature=engine.model_signature(m)
   except ValueError:
    # Unknown dynamic-choice layouts remain byte-strict rather than taking the
    # entire editor offline merely because optional history cannot normalize them.
    raw=type(m)();raw.CopyFrom(m);raw.ClearField('column');signature=b'raw:'+raw.SerializeToString(deterministic=True)
   models.append((m.column if m.HasField('column') else ci,signature.hex()))
  rows.append((r,c.SerializeToString(deterministic=True).hex(),models))
 return hashlib.sha256(json.dumps([root.SerializeToString(deterministic=True).hex(),rows],separators=(',',':')).encode()).hexdigest()

class History:
 def __init__(self):self.undo=[];self.redo=[];self.current=None;self.scope=None
 def sync(self,engine):
  scope=(engine.snapshot.get('folder'),engine.snapshot.get('position'));current=fingerprint(engine)
  if scope!=self.scope or self.current is not None and current!=self.current:self.undo.clear();self.redo.clear()
  self.current=current;self.scope=scope
 def view(self):return dict(canUndo=bool(self.undo),canRedo=bool(self.redo))
 def record(self,before,after,action):
  if before==after:return
  self.redo.clear();self.undo.append((before,after,action));self.undo=self.undo[-64:];self.current=after

def history(engine):
 if not hasattr(engine,'edit_history'):engine.edit_history=History()
 return engine.edit_history

def raw_parameter(engine,body):
 cell=engine.cell(body);model=engine.model_at(engine.preset,cell.row,cell.column);index=body.get('index')
 if type(index) is not int:raise FeatureRejected('Choose a valid parameter.')
 parameter=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==index),None) if model else None
 spec=next((p for p in cell.wire_model(lambda:engine.q.catalog).parameters if p.index==index),None)
 if parameter is None or spec is None or spec.hidden or spec.type in ('empty','meter','grMeter','string'):raise FeatureRejected('This parameter cannot be assigned.')
 return cell,index,parameter

def wait(engine,predicate,message):
 until=time.monotonic()+3
 while True:
  engine.refresh()
  try:confirmed=predicate()
  except (ValueError,LookupError) as error:raise RuntimeError(message+' The target changed during readback; nothing was retried.') from error
  if confirmed:return engine.snapshot
  if time.monotonic()>=until:raise RuntimeError(message+' Nothing was retried.')
  time.sleep(.04)

def scene_number(value):
 if type(value) is not int or not 0<=value<8:raise FeatureRejected('Choose scene A–H.')
 return value

def command(engine,b):
 action=b['action']
 from pedalbridge.qc_engine import bulk_library
 if action in bulk_library.ACTIONS:return bulk_library.command(engine,b)
 from pedalbridge.qc_engine import two_track,preset_files
 if action in two_track.ACTIONS:return two_track.command(engine,b)
 if action in preset_files.ACTIONS:return preset_files.command(engine,b)
 from pedalbridge.qc_engine import capture_library
 if action in capture_library.ACTIONS:return capture_library.command(engine,b)
 from pedalbridge.qc_engine import ir_files
 if action in ir_files.ACTIONS:return ir_files.command(engine,b)
 from pedalbridge.qc_engine import ir_features
 if action in ir_features.ACTIONS:return ir_features.command(engine,b)
 from pedalbridge.qc_engine import looper_features
 if action in looper_features.ACTIONS:return looper_features.command(engine,b)
 from pedalbridge.qc_engine import calibration
 if action in calibration.ACTIONS:return calibration.command(engine,b)
 from pedalbridge.qc_engine import library_features
 if action in library_features.ACTIONS:return library_features.command(engine,b)
 from pedalbridge.qc_engine import advanced_features
 if action in advanced_features.ACTIONS:return advanced_features.command(engine,b)
 if action in ('physicalIO','physicalIOSet'):
  from pedalbridge.qc_engine.physical_io import command as io_command
  return io_command(engine,b)
 if action in ('globalEQ','globalEQSet','globalEQBypass'):
  from pedalbridge.qc_engine.global_eq import command as eq_command
  return eq_command(engine,b)
 if action in ('undo','redo'):
  h=history(engine);h.sync(engine);stack=h.undo if action=='undo' else h.redo
  if not stack:raise FeatureRejected('No confirmed QCPad edit is available to '+action+'.')
  item=stack[-1];target=item[0] if action=='undo' else item[1]
  getattr(engine.q,action)()
  wait(engine,lambda:fingerprint(engine)==target,'The pedal did not confirm '+action+'.')
  stack.pop();(h.redo if action=='undo' else h.undo).append(item);h.current=target
 elif action in ('sceneLabel','sceneColor'):
  scene=scene_number(b.get('scene'))
  if action=='sceneLabel':
   name=b.get('name')
   if not isinstance(name,str) or not name.strip() or len(name.strip())>32:raise FeatureRejected('Scene name must contain 1–32 characters.')
   name=name.strip();engine.q.set_scene_label(scene,name)
   wait(engine,lambda:len(engine.preset.scene_labels)>scene and engine.preset.scene_labels[scene]==name,'Scene name was not confirmed.')
  else:
   color=b.get('color')
   if not isinstance(color,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',color):raise FeatureRejected('Choose a scene color.')
   try:argb=0xff000000|int(color[1:],16)
   except ValueError:raise FeatureRejected('Choose a scene color.') from None
   engine.q.set_scene_color(scene,argb)
   wait(engine,lambda:len(engine.preset.scene_colors)>scene and engine.preset.scene_colors[scene]&0xffffff==argb&0xffffff,'Scene color was not confirmed.')
 elif action in ('sceneCopy','sceneSwap'):
  source=scene_number(b.get('from'));destination=scene_number(b.get('to'))
  if source==destination:raise FeatureRejected('Choose two different scenes.')
  # Inspect all scene parameter values, metadata and bypass after the one native copy.
  before=scene_signature(engine.preset,source);other=scene_signature(engine.preset,destination)
  engine.q.copy_scene(source,destination,swap=action=='sceneSwap')
  wait(engine,lambda:scene_signature(engine.preset,destination)==before and (action!='sceneSwap' or scene_signature(engine.preset,source)==other),'Scene copy/swap was not confirmed.')
 elif action in ('laneParameter','split','routing'):
  from pedalbridge.qc_engine.routing_features import command as routing_command
  return routing_command(engine,b)
 elif action=='sceneMode':
  cell,index,prm=raw_parameter(engine,b);enabled=b.get('enabled')
  if type(enabled) is not bool:raise FeatureRejected('Choose scene assignment on or off.')
  if enabled and prm.expression:raise FeatureRejected('Remove the expression assignment before assigning Scenes.')
  engine.q.set_param_scene_mode(cell,index,enabled)
  wait(engine,lambda:raw_parameter(engine,b)[2].scene_mode==enabled,'Scene assignment was not confirmed.')
 elif action=='expression':
  cell,index,prm=raw_parameter(engine,b);pedal=b.get('pedal')
  if type(pedal) is not int or pedal not in (0,1,2):raise FeatureRejected('Choose None, EXP 1 or EXP 2.')
  low=b.get('minimum',0);high=b.get('maximum',1)
  if any(type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=1 for v in (low,high)):raise FeatureRejected('Expression ranges must be between 0 and 100%.')
  if pedal and prm.scene_mode:raise FeatureRejected('Unassign this parameter from Scenes before assigning an expression pedal.')
  if pedal:engine.q.set_expression(cell,index,pedal=pedal,minimum=values.Encoded(low),maximum=values.Encoded(high))
  else:engine.q.clear_expression(cell,index)
  def confirmed():
   p=raw_parameter(engine,b)[2]
   return p.expression==pedal and (not pedal or abs(p.expression_min-low)<.0001 and abs(p.expression_max-high)<.0001)
  wait(engine,confirmed,'Expression assignment was not confirmed.')
 else:raise FeatureRejected('Unsupported editing operation.')
 return engine.snapshot

def scene_signature(preset,scene):
 result=[]
 for ri,row in enumerate(preset.chains):
  for ci,model in enumerate(row.models):
   if not model.hash:continue
   for pi,param in enumerate(model.params):
    if not param.scene_mode:continue
    values_=param.param_values
    result.append((ri,ci,pi,values_[min(scene,len(values_)-1)].SerializeToString().hex() if values_ else ''))
 # Scene labels/colors are separately editable. Copy semantics are verified for
 # tone/bypass data; firmware may preserve the destination's label and color.
 for ri,row in enumerate(preset.chains):
  for ci,model in enumerate(row.models):
   if model.hash:
    from pyquadcortex import protocol
    from pyquadcortex.protocol.targets import Block
    states=protocol.bypass_state(preset,Block(ri,ci,model.hash)).scenes
    result.append((ri,ci,'bypass',states[min(scene,len(states)-1)] if states else False))
 return result
