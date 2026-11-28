"""Existing Neural Capture references. Never records or uploads capture audio."""
import time,re
from pyquadcortex.protocol import targets
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected,wait
from pedalbridge.qc_engine.advanced_features import send_model
ACTIONS={'captureLibrary','captureAssign'}
ROOT='local_nc_root'
DOWNLOADS='cloud-2-1'
MODELS={'1':14000,'2':14001}
def read_folder(engine,key=ROOT):
 rid=engine.q._t.next_request_id();m=pa.FileMessage(action=pa.MessageAction.READ,type=2,request_id=rid);m.folder.key=key
 reply=engine.q._t.await_broadcast(pa.FileMessage,lambda:engine.q._t.send(m),timeout=8,match=lambda r:r.HasField('request_id') and r.request_id==rid and r.type==2 and r.folder.key==key)
 folder=pa.FolderInfo();folder.CopyFrom(reply.folder);return folder

def records(engine,fresh=False):
 cache=getattr(engine,'capture_cache',None)
 if fresh or not cache or time.monotonic()-cache[0]>30:
  folder=read_folder(engine);engine.capture_local_keys={e.key for e in folder.files};engine.capture_download_keys=set();engine.capture_download_error=False
  try:
   downloads=read_folder(engine,DOWNLOADS)
   if downloads.is_cloud or not downloads.is_downloads:raise FeatureRejected('Capture Downloads did not identify a local downloaded library.')
   engine.capture_download_keys={e.key for e in downloads.files}
   for e in downloads.files:
    if e.key not in engine.capture_local_keys:folder.files.add().CopyFrom(e)
  except TimeoutError:engine.capture_download_error=True
  engine.capture_cache=(time.monotonic(),folder)
 return engine.capture_cache[1]
def view(e):return dict(key=e.key,name=e.name,author=e.author,instrument=e.instrument,version=e.version,readonly=e.is_readonly,gain=e.gain)
def library(engine,b):
 query=b.get('query','');version=b.get('version','all');origin=b.get('origin','all');instrument=b.get('instrument','all');offset=b.get('offset',0)
 if not isinstance(query,str) or len(query)>120 or version not in ('all','1','2') or origin not in ('all','user','factory') or instrument not in ('all',0,1,2,3,4,5) or type(offset) is not int or offset<0 or offset>100000:raise FeatureRejected('Choose valid Capture search filters.')
 entries=records(engine,b.get('refresh') is True).files
 filtered=sorted((e for e in entries if e.key and e.name and query.casefold() in (e.name+' '+e.author).casefold() and (version=='all' or e.version==version) and (origin=='all' or e.is_readonly==(origin=='factory')) and (instrument=='all' or e.instrument==instrument)),key=lambda e:(e.name.casefold(),e.key))
 return dict(entries=[dict(view(e),sourceFolder=DOWNLOADS if e.key in getattr(engine,'capture_download_keys',set()) and e.key not in getattr(engine,'capture_local_keys',set()) else ROOT) for e in filtered[offset:offset+48]],total=len(filtered),offset=offset,pageSize=48,libraryTotal=len(entries),downloadsUnavailable=getattr(engine,'capture_download_error',False))

def reference(model):
 if model is None:return ''
 p=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==5),None)
 return p.param_values[0].string_value if p and p.param_values else ''
def assign_command(engine,b):
 if b['action']=='captureLibrary':return library(engine,b)
 key=b.get('key');name=b.get('name')
 if not isinstance(key,str) or not re.fullmatch('[0-9a-fA-F]{64}',key) or not isinstance(name,str):raise FeatureRejected('Choose an existing capture from this pedal.')
 entry=next((e for e in records(engine,True).files if e.key==key and e.name==name),None)
 if entry is None or entry.version not in MODELS:raise FeatureRejected('Capture changed or its version is unsupported. Refresh the library.')
 cell=engine.cell(b);old=engine.model_at(engine.preset,cell.row,cell.column);wanted=MODELS[entry.version]
 if old and old.hash:
  if (b.get('context') or {}).get('model')!=old.hash:raise FeatureRejected('The selected block changed. Refresh before loading a capture.')
  if old.hash!=wanted:raise FeatureRejected('Select an empty cell or a Capture '+entry.version+' block. Existing effects and other Capture versions are preserved.')
 else:
  if (b.get('context') or {}).get('model') not in (None,0):raise FeatureRejected('The selected block changed.')
  if not any(m['id']==wanted for m in engine.catalog):raise FeatureRejected('This Capture version is unavailable on the pedal.')
  engine.q.set_block(targets.Block(cell.row,cell.column,wanted));engine.refresh();old=engine.model_at(engine.preset,cell.row,cell.column)
  if old is None or old.hash!=wanted:raise RuntimeError('Capture block placement was not confirmed; nothing was retried.')
 model=bp.Model();model.CopyFrom(old);bypass=bp.ColBypass();bypass.CopyFrom(engine.preset.bypass[cell.row].colBypass[cell.column])
 p=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==5),None)
 if p is None or not p.param_values:raise FeatureRejected('This block has no native capture reference.')
 for v in p.param_values:v.string_value=key+name
 expected=engine.model_signature(model);others=engine.model_signatures(engine.preset).copy();others[engine.model_signature(old)]-=1
 if not others[engine.model_signature(old)]:del others[engine.model_signature(old)]
 others[expected]+=1
 # Native loading resets tone controls. Load once, then restore the complete
 # numeric/Scene/EXP model after the reference has arrived. Never reset the block.
 engine.q.set_capture(targets.Block(cell.row,cell.column),entry)
 wait(engine,lambda:reference(engine.model_at(engine.preset,cell.row,cell.column))==key+name,'Capture load was not confirmed.')
 patch=bp.Model();patch.CopyFrom(model);patch.ClearField('hash');del patch.params[:]
 for i,param in enumerate(model.params):
  index=param.index if param.HasField('index') else i
  if index==5:continue
  restored=patch.params.add();restored.CopyFrom(param);restored.index=index
 send_model(engine,cell.row,cell.column,patch,bypass)
 wait(engine,lambda:engine.model_signatures(engine.preset)==others and engine.preset.bypass[cell.row].colBypass[cell.column]==bypass,'Capture settings were not fully confirmed.')
 return engine.snapshot

# These are native folder memberships: copying or moving a reference never
# requests delete_from_library and never records, replaces or deletes capture data.
ACTIONS.update({'captureFolders','captureCreateFolder','captureMove','captureCopy'})
def folder_view(f):return dict(key=f.key,name='Downloads' if f.is_downloads else f.name,parent=f.parent_key,factory=f.is_factory,cloud=f.is_cloud,downloads=f.is_downloads)
def folders(engine):
 # READ enumerates the capture tree; a bounded collect also works when the
 # connection's initial listing has not finished. Never mix IR/preset folders.
 messages=[]
 if time.monotonic()-getattr(engine,'capture_folder_scan_at',-1000)>30:
  messages=engine.q._t.collect(pa.FileMessage,lambda:engine.q._t.send(pa.FileMessage(action=pa.MessageAction.READ,type=2)),seconds=5,match=lambda m:bool(m.folder.key) and not m.folder.is_cloud)
  engine.capture_folder_scan_at=time.monotonic()
 known=getattr(engine,'capture_folders',{}).copy()
 for m in messages:
  f=pa.FolderInfo();f.CopyFrom(m.folder);del f.files[:];known[f.key]=f
 # Short/initial directory pushes may omit user-folder parent metadata.
 # Resolve the small numeric user-folder set explicitly before ancestry filtering.
 for key in list(known):
  if re.fullmatch(r'[0-9]+_q',key):
   try:
    f=read_folder(engine,key);del f.files[:];known[key]=f
   except TimeoutError:known.pop(key,None)
 for key in (ROOT,'1_q'):
  if key not in known:
   f=read_folder(engine,key);del f.files[:];known[key]=f
 try:
  downloaded=read_folder(engine,DOWNLOADS)
  if downloaded.is_downloads and not downloaded.is_cloud:del downloaded.files[:];known[DOWNLOADS]=downloaded
 except TimeoutError:pass
 valid={ROOT,DOWNLOADS}
 for _ in range(12):
  added={k for k,f in known.items() if f.parent_key in valid and not f.is_cloud}
  if added<=valid:break
  valid|=added
 engine.capture_folders={k:v for k,v in known.items() if k in valid}
 return dict(folders=[folder_view(f) for f in engine.capture_folders.values()])
def checked_folder(engine,key,write=False):
 known=getattr(engine,'capture_folders',{})
 if not isinstance(key,str) or key not in (ROOT,DOWNLOADS) and not re.fullmatch(r'[0-9]+_[qf]',key):raise FeatureRejected('Choose a native local Capture folder.')
 f=read_folder(engine,key)
 if key==DOWNLOADS:
  if f.is_cloud or not f.is_downloads:raise FeatureRejected('Choose local Capture Downloads.')
  if write:raise FeatureRejected('Downloaded captures can be loaded here. Manage their folders in Cortex Control for now.')
  return f
 parent=f;seen=set()
 # Numeric IDs are shared with IRs. Establish ancestry using fresh native
 # metadata, rather than trusting either a client path or the type selector.
 user=key=='1_q'
 for _ in range(12):
  copy=pa.FolderInfo();copy.CopyFrom(parent);del copy.files[:];known[parent.key]=copy
  if parent.key==ROOT:break
  if parent.is_cloud or not parent.parent_key or parent.key in seen:raise FeatureRejected('Choose a local Capture folder.')
  seen.add(parent.key);user=user or parent.parent_key=='1_q'
  parent=read_folder(engine,parent.parent_key)
 else:raise FeatureRejected('Capture folder ancestry is incomplete.')
 engine.capture_folders=known
 if parent.key!=ROOT or f.is_cloud:raise FeatureRejected('Choose a local Capture folder.')
 if write and (f.is_factory or not user):raise FeatureRejected('Choose a folder inside My Captures. Factory content is preserved.')
 return f

def record_signature(e):
 p=pa.ProductData();p.CopyFrom(e);p.ClearField('index');return p.SerializeToString(deterministic=True)
def file_set(f):return {e.key:record_signature(e) for e in f.files if e.key}
def command(engine,b):
 action=b['action']
 if action=='captureFolders':return folders(engine)
 if action=='captureLibrary' and b.get('folder')==ROOT:
  result=library(engine,b);result['folder']=dict(key=ROOT,name='All captures',parent='',factory=False,cloud=False,downloads=False);return result
 if action=='captureLibrary' and b.get('folder'):
  f=checked_folder(engine,b['folder']);all_records=records(engine,b.get('refresh') is True);known={e.key:e for e in all_records.files};expanded=pa.FolderInfo();expanded.CopyFrom(f);del expanded.files[:]
  for ref in f.files:
   if ref.key in known:expanded.files.add().CopyFrom(known[ref.key])
  original=engine.capture_cache
  try:
   engine.capture_cache=(time.monotonic(),expanded);result=library(engine,{**b,'refresh':False});result['folder']=folder_view(f);return result
  finally:engine.capture_cache=original
 if action=='captureCreateFolder':
  parent=checked_folder(engine,b.get('folder'),True);name=b.get('name')
  if not isinstance(name,str) or not name.strip() or len(name.strip())>40 or re.search(r'[/\\\x00-\x1f]',name):raise FeatureRejected('Folder name must contain 1–40 characters without slashes.')
  name=name.strip();known=folders(engine)['folders']
  if any(f['parent']==parent.key and f['name'].casefold()==name.casefold() for f in known):raise FeatureRejected('A folder with that name already exists.')
  m=pa.FileMessage(action=pa.MessageAction.CREATE,type=2);m.folder.key='';m.folder.parent_key=parent.key;m.folder.name=name;m.folder.is_factory=False;m.folder.is_favorites=False
  reply=engine.q._t.await_broadcast(pa.FileMessage,lambda:engine.q._t.send(m),timeout=8,match=lambda r:r.type==2 and r.folder.name==name and r.folder.parent_key==parent.key and bool(r.folder.key) and not r.folder.is_factory)
  f=pa.FolderInfo();f.CopyFrom(reply.folder);del f.files[:];engine.capture_folders[f.key]=f
  if read_folder(engine,f.key).files:raise RuntimeError('New folder was not empty. Nothing was placed inside it.')
  return folder_view(f)
 if action in ('captureMove','captureCopy'):
  source=checked_folder(engine,b.get('folder'),action=='captureMove');dest=checked_folder(engine,b.get('destinationFolder'),True)
  if source.is_downloads:raise FeatureRejected('Downloaded captures can be loaded here. Manage their folders in Cortex Control for now.')
  if source.key==dest.key:raise FeatureRejected('Choose a different destination folder.')
  catalog=records(engine,True);catalog_before=file_set(catalog);full={e.key:e for e in catalog.files};e=next((e for e in source.files if e.key==b.get('key')),None);display=full.get(b.get('key'))
  if e is None or display is None or display.name!=b.get('name'):raise FeatureRejected('Capture changed. Refresh before organizing it.')
  if any(v.key==e.key or full.get(v.key) and full[v.key].name.casefold()==display.name.casefold() for v in dest.files):raise FeatureRejected('This capture or its name already exists in the destination folder.')
  before_source=file_set(source);before_dest=file_set(dest);expected_source=dict(before_source)
  if action=='captureMove':expected_source.pop(e.key)
  expected_keys=set(before_dest)|{e.key}
  m=pa.FileMessage(action=pa.MessageAction.MOVE if action=='captureMove' else pa.MessageAction.COPY,type=2)
  m.folder.key=source.key;m.folder.is_factory=source.is_factory;m.folder.is_downloads=False;m.folder.files.add(key=e.key);m.to_folder.key=dest.key
  if action=='captureMove':m.to_folder.files.add(index=max([v.index for v in dest.files]+[-1])+1)
  else:m.to_folder.files.add()
  engine.q._t.send(m)
  until=time.monotonic()+8
  while True:
   left=read_folder(engine,source.key);right=read_folder(engine,dest.key)
   actual=file_set(right);other={k:v for k,v in actual.items() if k!=e.key}
   if file_set(left)==expected_source and set(actual)==expected_keys and other==before_dest and file_set(records(engine,True))==catalog_before:return dict(moved=action=='captureMove',folder=folder_view(right),key=e.key)
   if time.monotonic()>=until:raise RuntimeError('Capture folder change was not fully confirmed. Nothing was retried; refresh both folders.')
   time.sleep(.1)
 return assign_command(engine,b)
