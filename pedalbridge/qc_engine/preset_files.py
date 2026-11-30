"""Versioned individual QCPad preset files and bounded, single-use imports.

Not a Cortex Control plugin XML or full-device backup. Assets are references,
not bundled audio. Files never expose a general protobuf/USB message endpoint.
"""
import base64,hashlib,json,math,re,secrets,time,types
from google.protobuf.message import DecodeError
from google.protobuf.unknown_fields import UnknownFieldSet
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected,fingerprint,wait
from pedalbridge.qc_engine.library_features import folder,entries,record
ACTIONS={'presetExport','presetFileBegin','presetFileChunk','presetFilePreview','presetFileCancel','presetFileImport'}
MAX_DOCUMENT=512*1024;MAX_PAYLOAD=256*1024;FORMAT='QCPadPreset';SCHEMA=1

def text(value,limit=4096):
 if not isinstance(value,str) or len(value)>limit or '\x00' in value:raise FeatureRejected('Preset contains invalid text.')
 return value

def validate(p,allowed):
 if not 1<=len(p.chains)<=4:raise FeatureRejected('Preset must contain a valid four-row grid.')
 def bounded(message,depth=0):
  if depth>20:raise FeatureRejected('Preset data is nested too deeply.')
  for unknown in UnknownFieldSet(message):
   # Measured CorOS4.1.1 adds one opaque boolean to stomp assignments.
   # Preserve it byte-for-byte; other unknown schema extensions stay refused.
   if not (message.DESCRIPTOR.full_name=='StompModeAssignment' and unknown.field_number==4 and unknown.wire_type==0 and unknown.data in (0,1)):raise FeatureRejected('Preset uses unsupported newer fields.')
  for field,value in message.ListFields():
   values=list(value) if field.is_repeated else [value]
   if len(values)>4096:raise FeatureRejected('Preset data has too many entries.')
   if field.message_type and field.message_type.GetOptions().map_entry:continue
   for item in values:
    if field.type==field.TYPE_MESSAGE:bounded(item,depth+1)
    elif field.type in (field.TYPE_FLOAT,field.TYPE_DOUBLE) and not math.isfinite(item):raise FeatureRejected('Preset contains a nonfinite number.')
    elif field.type==field.TYPE_STRING:text(item)
 bounded(p)
 rows=set();models=[];references=[]
 for ri,r in enumerate(p.chains):
  row=r.row if r.HasField('row') else ri
  if not 0<=row<4 or row in rows or len(r.models)>8:raise FeatureRejected('Preset grid rows are invalid.')
  from pyquadcortex.protocol.enums import Input,Output
  try:Input(r.in_portid);Output(r.out_portid)
  except ValueError:raise FeatureRejected('Preset uses an unsupported routing destination.')
  rows.add(row);columns=set()
  for ci,m in enumerate(r.models):
   col=m.column if m.HasField('column') else ci
   if not 0<=col<8 or col in columns:raise FeatureRejected('Preset grid columns are invalid.')
   columns.add(col)
   if not m.hash:continue
   if m.hash not in allowed:raise FeatureRejected('Preset contains a model unavailable on this pedal.')
   models.append(m.hash)
   if len(m.params)>256:raise FeatureRejected('Preset has too many model parameters.')
   indexes=set()
   for i,param in enumerate(m.params):
    index=param.index if param.HasField('index') else i
    if not 0<=index<256 or index in indexes or len(param.param_values)>8:raise FeatureRejected('Preset parameters are invalid.')
    indexes.add(index)
    for value in param.param_values:
     kind=value.WhichOneof('value')
     if kind=='float_value' and (not math.isfinite(value.float_value) or not 0<=value.float_value<=1):raise FeatureRejected('Preset has an invalid numeric parameter.')
     if kind=='string_value':
      text(value.string_value)
      if value.string_value:references.append(value.string_value)
    for field in ('expression_min','expression_max'):
     value=getattr(param,field)
     if not math.isfinite(value) or not 0<=value<=1:raise FeatureRejected('Preset has an invalid expression range.')
 bypass_rows=set()
 for ri,row in enumerate(p.bypass):
  index=row.row if row.HasField('row') else ri
  if not 0<=index<4 or index in bypass_rows:raise FeatureRejected('Preset bypass row is invalid.')
  bypass_rows.add(index)
  if len(row.colBypass)>8:raise FeatureRejected('Preset bypass grid is invalid.')
  columns=set()
  for ci,column in enumerate(row.colBypass):
   index=column.column if column.HasField('column') else ci
   if not 0<=index<8 or index in columns:raise FeatureRejected('Preset bypass column is invalid.')
   columns.add(index)
   if len(column.sceneBypass)>8:raise FeatureRejected('Preset has too many bypass scenes.')
 if len(p.scene_labels)>8 or len(p.scene_colors)>8 or p.default_scene>7:raise FeatureRejected('Preset scenes are invalid.')
 for name in p.scene_labels:text(name,128)
 text(p.name,60)
 for description in p.description:text(description)
 for s in p.stomp_mode_assignments:
  if not 0<=s.row<4 or not 0<=s.column<8 or not 0<=s.stomp_index<8:raise FeatureRejected('Preset footswitch assignment is invalid.')
 return dict(blocks=len(models),models=sorted(set(models)),references=len(set(references)),scenes=max(1,len(p.scene_labels)))

def preset_sounds(preset):
 """Collect all scene sound IDs from the native payload, not editable file notes."""
 captures=[];irs=[]
 def values(model,index):
  param=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==index),None)
  return [v.string_value if v.WhichOneof('value')=='string_value' else '' for v in param.param_values] if param else []
 for ri,row in enumerate(preset.chains):
  for ci,model in enumerate(row.models):
   location=f"Row {(row.row if row.HasField('row') else ri)+1}, block {(model.column if model.HasField('column') else ci)+1}"
   if model.hash in (14000,14001):
    for key in set(values(model,5))-{''}:captures.append(dict(key=key,location=location,version='2' if model.hash==14001 else '1'))
   if model.hash in range(29001,29009):
    for slot,index,nameindex in [(1,2,22),(2,10,23)]:
     keys=values(model,index);names=values(model,nameindex)
     for n,key in enumerate(keys):
      if key and key not in ('0','none'):irs.append(dict(key=key,name=names[min(n,len(names)-1)] if names else '',location=location,slot=slot))
 return captures,irs

def sound_check(engine,preset):
 """Fresh read-only destination inventory. Names never prove a sound matches."""
 captures,irs=preset_sounds(preset);items=[];capture_entries=[];ir_entries=[]
 capture_complete=True;ir_complete=True
 if captures:
  try:
   from pedalbridge.qc_engine.capture_library import records
   capture_entries=list(records(engine,True).files)
   capture_complete=not getattr(engine,'capture_download_error',False)
  except Exception:capture_complete=False
 if irs:
  try:ir_entries=list(engine.q.list_irs(timeout=6))
  except Exception:ir_complete=False
 for kind,refs,entries,complete in [('Capture',captures,capture_entries,capture_complete),('IR',irs,ir_entries,ir_complete)]:
  seen=set()
  for ref in refs:
   raw=ref['key'];key=raw;name=ref.get('name','')
   # Native Capture strings concatenate the 64-character content hash and name.
   if kind=='Capture' and re.fullmatch(r'[0-9a-fA-F]{64}.*',raw):key=raw[:64];name=raw[64:]
   identity=(key,ref['location'],ref.get('slot'))
   if identity in seen:continue
   seen.add(identity)
   found=next((e for e in entries if e.key==key and (kind!='Capture' or getattr(e,'version','')==ref['version'])),None)
   status='found' if found else ('missing' if complete else 'unchecked')
   items.append(dict(kind=kind,key=key,name=name or (getattr(found,'name','') if found else '') or 'Name unavailable',location=ref['location'],slot=ref.get('slot'),status=status))
 problems=sorted((i for i in items if i['status']!='found'),key=lambda i:(i['kind'],i['key'],i['location'],i['slot'] or 0))
 signature=hashlib.sha256(json.dumps(problems,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return dict(sounds=items,missingSounds=sum(i['status']=='missing' for i in items),uncheckedSounds=sum(i['status']=='unchecked' for i in items),soundCheck=signature)

def unresolved_fields(preset,check):
 """Only unverified audio selections may differ after native loading."""
 bad={(i['kind'],i['key']) for i in check['sounds'] if i['status']!='found'};mask={}
 for ri,row in enumerate(preset.chains):
  for ci,model in enumerate(row.models):
   cell=(row.row if row.HasField('row') else ri,model.column if model.HasField('column') else ci)
   params={p.index if p.HasField('index') else i:p for i,p in enumerate(model.params)}
   for index,param in params.items():
    kind='Capture' if model.hash in (14000,14001) and index==5 else 'IR' if model.hash in range(29001,29009) and index in (2,10) else None
    if not kind:continue
    for scene,value in enumerate(param.param_values):
     if value.WhichOneof('value')!='string_value':continue
     key=value.string_value
     if kind=='Capture' and re.fullmatch(r'[0-9a-fA-F]{64}.*',key):key=key[:64]
     if (kind,key) not in bad:continue
     fields=mask.setdefault(cell,set());fields.add((index,scene))
     nameindex={2:22,10:23}.get(index)
     if nameindex in params and params[nameindex].param_values:fields.add((nameindex,min(scene,len(params[nameindex].param_values)-1)))
 return mask

def import_signature(engine,preset,mask):
 clone=bp.BinaryPreset();clone.CopyFrom(preset)
 for ri,row in enumerate(clone.chains):
  for ci,model in enumerate(row.models):
   cell=(row.row if row.HasField('row') else ri,model.column if model.HasField('column') else ci)
   fields=mask.get(cell,set())
   for pi,param in enumerate(model.params):
    index=param.index if param.HasField('index') else pi
    for scene,value in enumerate(param.param_values):
     if (index,scene) in fields and value.WhichOneof('value')=='string_value':value.string_value=''
 for ri,row in enumerate(clone.bypass):
  for ci,column in enumerate(row.colBypass):
   if (row.row if row.HasField('row') else ri,column.column if column.HasField('column') else ci) in mask:
    for scene in column.sceneBypass:scene.bypass=False
 return fingerprint(types.SimpleNamespace(preset=clone,model_signature=engine.model_signature))

def loading_signature(engine,preset,mask):
 # Native Capture loading resets controls/bypass. These are restored and checked
 # strictly AFTER this initial, bounded confirmation of the new saved slot.
 clone=bp.BinaryPreset();clone.CopyFrom(preset);capture_cells=set()
 for ri,row in enumerate(clone.chains):
  for ci,model in enumerate(row.models):
   if model.hash in range(29001,29009):
    for pi,param in enumerate(model.params):
     if (param.index if param.HasField('index') else pi) in (2,10,22,23):
      for value in param.param_values:
       if value.WhichOneof('value')=='string_value':value.string_value=''
   if model.hash not in (14000,14001):continue
   capture_cells.add((row.row if row.HasField('row') else ri,model.column if model.HasField('column') else ci))
   for param in model.params:param.ClearField('param_values')
 for ri,row in enumerate(clone.bypass):
  for ci,column in enumerate(row.colBypass):
   if (row.row if row.HasField('row') else ri,column.column if column.HasField('column') else ci) in capture_cells:
    for scene in column.sceneBypass:scene.bypass=False
 return import_signature(engine,clone,mask)

def resolved_import(preset,actual,mask):
 target=bp.BinaryPreset();target.CopyFrom(preset)
 def models(p):return {(r.row if r.HasField('row') else ri,m.column if m.HasField('column') else ci):m for ri,r in enumerate(p.chains) for ci,m in enumerate(r.models)}
 current=models(actual)
 for cell,model in models(target).items():
  fields=mask.get(cell,set());source=current[cell]
  params={p.index if p.HasField('index') else i:p for i,p in enumerate(source.params)}
  for pi,param in enumerate(model.params):
   index=param.index if param.HasField('index') else pi
   for scene,value in enumerate(param.param_values):
    if (index,scene) in fields:value.CopyFrom(params[index].param_values[scene])
 for ri,row in enumerate(target.bypass):
  for ci,column in enumerate(row.colBypass):
   if (row.row if row.HasField('row') else ri,column.column if column.HasField('column') else ci) in mask:
    for scene in column.sceneBypass:scene.bypass=True
 return target

def restore_import_irs(engine,target):
 # File loading can clear IR selections even when the WAV is already installed.
 # Assign through the typed IR controls after materializing the new slot.
 from pyquadcortex.protocol import targets
 library=None;selected=engine.snapshot['scene'];changed_scene=False
 def params(m):return {p.index if p.HasField('index') else i:p for i,p in enumerate(m.params)}
 for ri,row in enumerate(target.chains):
  for ci,model in enumerate(row.models):
   if model.hash not in range(29001,29009):continue
   r=row.row if row.HasField('row') else ri;c=model.column if model.HasField('column') else ci;wanted=params(model);current=params(engine.model_at(engine.preset,r,c))
   for slot,keyindex,nameindex in [(0,2,22),(1,10,23)]:
    if keyindex not in wanted or nameindex not in wanted:continue
    keyparam=wanted[keyindex];nameparam=wanted[nameindex]
    for scene,value in enumerate(keyparam.param_values):
     key=value.string_value
     if not key or key in ('none','0'):continue
     actual=current.get(keyindex);names=current.get(nameindex)
     name=nameparam.param_values[min(scene,len(nameparam.param_values)-1)].string_value if nameparam.param_values else ''
     if actual and scene<len(actual.param_values) and actual.param_values[scene].string_value==key and names and names.param_values[min(scene,len(names.param_values)-1)].string_value==name:continue
     if library is None:library=engine.q.list_irs(timeout=6)
     entry=next((e for e in library if e.key==key),None)
     if entry is None:raise RuntimeError('An IR is no longer on this pedal. Select it in the imported preset before using it.')
     cell=targets.Block(r,c)
     if keyparam.scene_mode:
      engine.q.set_param(cell,keyindex,key,scene=scene,promote=False);engine.q.set_param(cell,nameindex,entry.name,scene=scene,promote=False);changed_scene=True
      nameparam.param_values[min(scene,len(nameparam.param_values)-1)].string_value=entry.name
     else:
      engine.q.set_ir(cell,entry,slot=slot)
      for v in nameparam.param_values:v.string_value=entry.name
      break
 if changed_scene:engine.q.switch_scene(selected)
 engine.refresh()

def restore_import_bypass(engine,target,mask):
 # A separate bypass message must follow Capture parameter restoration.
 from pyquadcortex.protocol import targets
 cells=set(mask)
 for ri,row in enumerate(target.chains):
  for ci,model in enumerate(row.models):
   if model.hash in (14000,14001):cells.add((row.row if row.HasField('row') else ri,model.column if model.HasField('column') else ci))
 selected=engine.snapshot['scene'];linked=[]
 for row,col in cells:
  native=next(r for i,r in enumerate(target.bypass) if (r.row if r.HasField('row') else i)==row)
  column=next(c for i,c in enumerate(native.colBypass) if (c.column if c.HasField('column') else i)==col)
  if not column.sceneBypass:raise RuntimeError('The imported block has no bypass settings.')
  if column.sceneMode:linked.append((row,col,column))
  else:engine.q.set_bypass(targets.Block(row,col),column.sceneBypass[0].bypass)
 if linked:
  for scene in range(8):
   engine.q.switch_scene(scene)
   for row,col,column in linked:engine.q.set_bypass(targets.Block(row,col),column.sceneBypass[scene].bypass)
  engine.q.switch_scene(selected)

def dependency_note(engine,preset):
 """Read-only asset inventory; enumerate all scene references, never audio."""
 captures,irs=preset_sounds(preset);warnings=[]
 capture_names={};ir_names={}
 if captures:
  try:
   from pedalbridge.qc_engine.capture_library import records
   capture_names={e.key:e.name for e in records(engine).files if e.key and e.name}
  except Exception:warnings.append('QCPad could not read some Capture names. Use the sound IDs below to check them on the source pedal.')
 if irs and any(not item['name'] for item in irs):
  try:ir_names={e.key:e.name for e in engine.q.list_irs(timeout=6) if e.key and e.name}
  except Exception:warnings.append('QCPad could not read some IR names. Use the sound IDs below to check them on the source pedal.')
 lines=['Sounds needed for this preset',f'Preset: {preset.name or engine.snapshot.get("name", "Preset")}','','This preset file saves your blocks, scenes and settings. Capture and IR sound files are not included.','','On another Quad Cortex, add the sounds below before importing, or choose replacement sounds in the blocks. Download Captures from Cortex Cloud and import the original IR WAV files.','']
 for title,items,names in [('Captures',captures,capture_names),('IRs',irs,ir_names)]:
  lines.append(title+':');seen=set()
  for item in items:
   soundkey=item['key'];embedded=''
   if title=='Captures' and re.fullmatch(r'[0-9a-fA-F]{64}.*',soundkey):soundkey,embedded=soundkey[:64],soundkey[64:]
   if soundkey in seen:continue
   seen.add(soundkey);name=names.get(soundkey) or item.get('name') or embedded or 'Name unavailable'
   lines.append('  '+name)
  if not items:lines.append('  None')
  lines.append('')
 if '  Name unavailable' in lines:lines.append('Some sound names could not be read. Check the original pedal before sharing this preset.')
 return '\n'.join(lines)+'\n'

def export(engine):
 engine.refresh();p=engine.preset;raw=p.SerializeToString(deterministic=True)
 if len(raw)>MAX_PAYLOAD:raise FeatureRejected('Preset is too large for an individual file.')
 source=next((f for f in engine.snapshot.get('directory',[]) if f['key'].rstrip('/')==engine.snapshot.get('folder','').rstrip('/')),{})
 instrument=next((e.get('instrument',0) for e in source.get('entries',[]) if e['index']==engine.snapshot.get('position')),0)
 document=dict(instrument=instrument,format=FORMAT,version=SCHEMA,firmware=engine.firmware,name=engine.snapshot.get('name') or p.name or 'Preset',payload=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),assets='references-only')
 note=dependency_note(engine,p);document['dependencyNote']=note
 content=json.dumps(document,ensure_ascii=False,indent=2)+'\n';name=re.sub(r'[\\/:\x00-\x1f]','_',document['name']).strip()[:60] or 'Preset'
 return dict(filename=name+'.qcpreset',text=content,bytes=len(content.encode()),dependencyFilename=name+' - Sounds needed.txt',dependencyText=note)

def decode(content,firmware,allowed):
 if not isinstance(content,str) or len(content.encode())>MAX_DOCUMENT:raise FeatureRejected('Preset file exceeds the size limit.')
 try:d=json.loads(content)
 except (ValueError,RecursionError):raise FeatureRejected('This is not a valid QCPad preset file.')
 if not isinstance(d,dict) or d.get('format')!=FORMAT or type(d.get('version')) is not int or d['version']!=SCHEMA:raise FeatureRejected('Choose a supported .qcpreset file, not a plugin XML or full backup.')
 if d.get('firmware')!=firmware:raise FeatureRejected('This preset file was exported for a different CorOS version.')
 encoded=d.get('payload');digest=d.get('sha256')
 if not isinstance(encoded,str) or len(encoded)>((MAX_PAYLOAD+2)//3)*4 or not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise FeatureRejected('Preset file payload is invalid.')
 try:raw=base64.b64decode(encoded,validate=True)
 except ValueError:raise FeatureRejected('Preset file payload encoding is invalid.')
 if not raw or len(raw)>MAX_PAYLOAD or hashlib.sha256(raw).hexdigest()!=digest:raise FeatureRejected('Preset file checksum does not match.')
 try:p=bp.BinaryPreset.FromString(raw)
 except DecodeError:raise FeatureRejected('Preset file contains invalid preset data.')
 from pyquadcortex.protocol.enums import Instrument
 instrument=d.get('instrument',0)
 try:
  if type(instrument) is not int:raise ValueError()
  Instrument(instrument)
 except ValueError:raise FeatureRejected('Preset instrument tag is invalid.')
 summary=validate(p,allowed);summary['instrument']=instrument;summary['name']=text(d.get('name') or p.name,60)
 return p,summary

def stage(engine,b):
 s=getattr(engine,'file_stage',None)
 if not s or s['token']!=b.get('token') or time.monotonic()-s['time']>300:raise FeatureRejected('Choose the preset file again; the import preview expired.')
 return s

def command(engine,b):
 action=b['action']
 if action=='presetExport':return export(engine)
 if action=='presetFileBegin':
  size=b.get('bytes');digest=b.get('sha256')
  if type(size) is not int or not 1<=size<=MAX_DOCUMENT or not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise FeatureRejected('Preset file size or checksum is invalid.')
  engine.file_stage=dict(token=secrets.token_hex(16),bytes=size,sha256=digest,data='',time=time.monotonic(),preset=None)
  return dict(token=engine.file_stage['token'],offset=0)
 s=stage(engine,b)
 if action=='presetFileCancel':engine.file_stage=None;return dict(cancelled=True)
 if action=='presetFileChunk':
  value=b.get('data');offset=b.get('offset');limit=((s['bytes']+2)//3)*4
  if type(offset) is not int or offset!=len(s['data']) or not isinstance(value,str) or not 1<=len(value)<=24576 or not re.fullmatch('[A-Za-z0-9+/=]+',value) or len(s['data'])+len(value)>limit:raise FeatureRejected('Preset file transfer is incomplete or out of order.')
  s['data']+=value;return dict(offset=len(s['data']))
 if action=='presetFilePreview':
  try:raw=base64.b64decode(s['data'],validate=True)
  except ValueError:raise FeatureRejected('Preset file transfer is invalid.')
  if len(raw)!=s['bytes'] or hashlib.sha256(raw).hexdigest()!=s['sha256']:raise FeatureRejected('Preset file transfer checksum does not match.')
  try:content=raw.decode('utf-8')
  except UnicodeError:raise FeatureRejected('Preset file must contain UTF-8 text.')
  p,summary=decode(content,engine.firmware,{m['id'] for m in engine.catalog});summary.update(sound_check(engine,p));s['preset']=p;s['summary']=summary
  return {**summary,'token':s['token']}
 if action!='presetFileImport':raise FeatureRejected('Unsupported preset file operation.')
 if s['preset'] is None:raise FeatureRejected('Preview the file before importing.')
 key=b.get('folder');folder(engine,key,True);position=b.get('position');name=b.get('name')
 if type(position) is not int or not 0<=position<256 or not isinstance(name,str) or not name.strip() or len(name)>60 or re.search(r'[/\\\x00-\x1f]',name):raise FeatureRejected('Choose an empty slot and a valid preset name.')
 name=name.strip();before=entries(engine,key)
 if any(e.index==position and e.name for e in before):raise FeatureRejected('Import requires an empty slot. Existing presets are protected.')
 if any(e.name.casefold()==name.casefold() for e in before if e.name):raise FeatureRejected('That preset name already exists in this setlist. Choose a different name.')
 if engine.snapshot.get('dirty') and b.get('discard') is not True:raise FeatureRejected('Save current edits or confirm discarding them before importing and opening this preset.')
 check=sound_check(engine,s['preset'])
 if check['missingSounds'] or check['uncheckedSounds']:
  if b.get('allowMissingSounds') is not True or b.get('soundCheck')!=check['soundCheck'] or s['summary'].get('soundCheck')!=check['soundCheck']:
   raise FeatureRejected('The sound list needs checking again. Cancel and reopen the preset, then choose Continue if you want to import without those sounds. Nothing was imported.')
 p=bp.BinaryPreset();p.CopyFrom(s['preset']);p.name=name
 mask=unresolved_fields(p,check);expected=loading_signature(engine,p,mask);old=record(before)
 message=pa.FileMessage(action=pa.MessageAction.CREATE,type=0);message.folder.key=key;message.folder.is_factory=False;message.folder.files.add(index=position,name=name,instrument=s['summary']['instrument']);message.preset_payload.CopyFrom(p)
 engine.file_stage=None  # A possibly-sent write cannot be retried with this token.
 engine.q._t.send(message)
 wait(engine,lambda:engine.snapshot.get('folder','').rstrip('/')==key.rstrip('/') and engine.snapshot.get('position')==position and loading_signature(engine,engine.preset,mask)==expected,'The pedal did not confirm the imported preset completely.')
 if mask or any(m.hash in (14000,14001) or m.hash in range(29001,29009) for row in p.chains for m in row.models):
  # The CREATE materializes this new slot. Recall it once before restoring Capture
  # controls/bypass, which native first-save behavior can otherwise discard.
  engine.q.recall_preset(key,position)
  wait(engine,lambda:engine.snapshot.get('folder','').rstrip('/')==key.rstrip('/') and engine.snapshot.get('position')==position and loading_signature(engine,engine.preset,mask)==expected,'The new preset could not be re-opened safely.')
  desired=resolved_import(p,engine.preset,mask)
  restore_import_irs(engine,desired)
  final=fingerprint(types.SimpleNamespace(preset=desired,model_signature=engine.model_signature))
  from pedalbridge.qc_engine.edit_history import apply
  controls=bp.BinaryPreset();controls.CopyFrom(desired);controls.ClearField('bypass');controls.bypass.extend(engine.preset.bypass)
  controls_expected=fingerprint(types.SimpleNamespace(preset=controls,model_signature=engine.model_signature))
  if fingerprint(engine)!=controls_expected:apply(engine,controls)
  restore_import_bypass(engine,desired,mask)
  wait(engine,lambda:fingerprint(engine)==final,'The imported preset settings could not be restored completely.')
  if not engine.q.save_current_preset(key,position,name,confirm=True):raise RuntimeError('The imported preset could not be saved completely. Nothing was retried.')
  wait(engine,lambda:engine.snapshot.get('folder','').rstrip('/')==key.rstrip('/') and engine.snapshot.get('position')==position and fingerprint(engine)==final,'The imported preset did not retain its settings.')
 listed=entries(engine,key);created=next((e for e in listed if e.index==position),None)
 if created is None or created.instrument!=s['summary']['instrument']:raise RuntimeError('Imported instrument tag was not confirmed. Nothing was retried.')
 after=record(listed);stored=after.pop(position,None)
 if not stored or stored[0]!=name or after!=old:raise RuntimeError('Import listing preservation was not confirmed. Nothing was retried.')
 engine.refresh();return engine.snapshot
