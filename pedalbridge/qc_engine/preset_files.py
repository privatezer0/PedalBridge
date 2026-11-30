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
 lines=['Sounds needed for this QCPad preset',f'Preset: {preset.name or engine.snapshot.get("name", "Preset")}',f'Quad Cortex software: {engine.firmware}','','WHAT THIS EXPORT SAVES','The .qcpreset file saves your blocks, scenes, footswitch/expression assignments and control settings. Capture and IR sound files are not included. Keep this sound list with the preset file.','','USING THIS PRESET ON ANOTHER QUAD CORTEX','1. Add the sounds listed below to the other pedal first. Built-in sounds may already be there. Use the same Quad Cortex software version as the source pedal.','2. Captures: download the same Captures from Cortex Cloud onto the other pedal. For your own Captures, upload them from the source pedal\'s Directory first. For someone else\'s Captures, use their shared items or download links.','3. IRs: get the original WAV files. Connect QCPad to the other pedal, open IR library and import each WAV. Or connect the other pedal by USB to Cortex Control on a computer and drag the WAV files into its IRs Library.','4. In QCPad, choose Import preset file, select the .qcpreset and an empty slot on the other pedal.','5. If a block cannot find its sound, select that block, choose the matching Capture or IR from the other pedal and save the preset.','','SOUNDS TO CHECK']
 for title,items,names in [('Captures used',captures,capture_names),('IRs used',irs,ir_names)]:
  lines.append(title+':')
  if not items:lines.append('  None found in this preset.')
  seen=set()
  for item in items:
   identity=(item['key'],item['location'],item.get('slot'))
   if identity in seen:continue
   seen.add(identity);name=item.get('name') or names.get(item['key']) or 'Name could not be read'
   lines.extend([f'  {name}',f'    Sound ID: {item["key"]}',f'    {item["location"]}'+(f", IR slot {item['slot']}" if 'slot' in item else f", Capture V{item['version']}")])
  lines.append('')
 lines+=warnings+['','QCPad can export IR audio only when it kept the original WAV you imported. It cannot copy Capture audio or other IR audio out of the pedal. If you do not have a needed sound, ask the person who supplied the preset for the sound or a download link.','This list checks Capture and IR Loader blocks. It does not contain the sounds themselves.','Official instructions: https://neuraldsp.com/manual/quad-cortex']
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
   raise FeatureRejected('Some Captures or IRs are missing or could not be checked. Review the sound list again, then cancel or choose Import anyway. Nothing was imported.')
 p=bp.BinaryPreset();p.CopyFrom(s['preset']);p.name=name
 expected=fingerprint(types.SimpleNamespace(preset=p,model_signature=engine.model_signature));old=record(before)
 message=pa.FileMessage(action=pa.MessageAction.CREATE,type=0);message.folder.key=key;message.folder.is_factory=False;message.folder.files.add(index=position,name=name,instrument=s['summary']['instrument']);message.preset_payload.CopyFrom(p)
 engine.file_stage=None  # A possibly-sent write cannot be retried with this token.
 engine.q._t.send(message)
 wait(engine,lambda:engine.snapshot.get('folder','').rstrip('/')==key.rstrip('/') and engine.snapshot.get('position')==position and fingerprint(engine)==expected,'The pedal did not confirm the imported preset completely.')
 listed=entries(engine,key);created=next((e for e in listed if e.index==position),None)
 if created is None or created.instrument!=s['summary']['instrument']:raise RuntimeError('Imported instrument tag was not confirmed. Nothing was retried.')
 after=record(listed);stored=after.pop(position,None)
 if not stored or stored[0]!=name or after!=old:raise RuntimeError('Import listing preservation was not confirmed. Nothing was retried.')
 engine.refresh();return engine.snapshot
