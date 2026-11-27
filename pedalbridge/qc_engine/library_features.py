"""Native local preset librarian with exact listings and protected destinations."""
import re,time
from pyquadcortex.protocol.client import USER_SETLIST_ROOT,Setlist
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected

ACTIONS={'libraryBrowse','libraryCreate','libraryDeleteFolder','libraryMove','libraryCopy','libraryRename','libraryDelete'}
def folder(engine,key,write=False):
 if not isinstance(key,str):raise FeatureRejected('Choose a setlist.')
 entry=next((f for f in engine.snapshot.get('directory',[]) if f['key'].rstrip('/')==key.rstrip('/')),None)
 if not entry:raise FeatureRejected('Setlist changed. Refresh the directory.')
 if write and (entry.get('factory') or not key.startswith(USER_SETLIST_ROOT+'/')):raise FeatureRejected('Factory content is read-only.')
 return entry

def targeted_presets(q,setlist=Setlist.USER,timeout=8,include_empty=False):
 key=str(setlist).rstrip('/');msg=pa.FileMessage(action=pa.MessageAction.READ,type=0);msg.folder.key=key
 reply=q._t.await_broadcast(pa.FileMessage,lambda:q._t.send(msg),timeout=timeout,match=lambda m:m.folder.key.rstrip('/')==key and len(m.folder.files)==256 and {p.index for p in m.folder.files}==set(range(256)))
 items=sorted(reply.folder.files,key=lambda p:p.index)
 return items if include_empty else [p for p in items if p.name]
def entries(engine,key):return targeted_presets(engine.q,key,include_empty=True)
def record(items):return {e.index:(e.name,e.key) for e in items if e.name}
def listing(engine,key):
 f=folder(engine,key);return dict(folder=f['key'],name=f['name'],factory=f.get('factory',False),entries=[dict(index=e.index,name=e.name,instrument=int(e.instrument)) for e in entries(engine,key)])
def confirm(engine,key,test,message):
 until=time.monotonic()+8
 while True:
  items=entries(engine,key)
  if test(items):engine.refresh();return listing(engine,key)
  if time.monotonic()>=until:raise RuntimeError(message+' Nothing was retried.')
  time.sleep(.1)

def command(engine,b):
 if b['action'] in ('librarySpecial','libraryLocate','libraryFavorite'):return extended(engine,b)
 action=b['action'];key=b.get('folder',engine.snapshot.get('folder'))
 if action=='libraryBrowse':return listing(engine,key)
 if action=='libraryCreate':
  name=b.get('name')
  if not isinstance(name,str) or not name.strip() or len(name.strip())>40 or name.strip() in ('.','..') or re.search(r'[/\\\x00-\x1f]',name):raise FeatureRejected('Setlist name must contain1–40 characters without slashes.')
  name=name.strip();wanted=USER_SETLIST_ROOT+'/'+name
  if any(f['key'].rstrip('/')==wanted for f in engine.snapshot.get('directory',[])):raise FeatureRejected('A setlist with that name exists.')
  engine.q.create_setlist(name)
  found=entries(engine,wanted)
  if any(e.name for e in found):raise RuntimeError('New setlist is not empty. Nothing was changed inside it.')
  f=dict(key=wanted,name=name,factory=False,entries=[])
  with engine.folder_lock:engine.folders[wanted]=f
  engine.refresh();return listing(engine,wanted)
 elif action=='libraryDeleteFolder':
  raise FeatureRejected('Empty-setlist deletion is not yet confirmed on this firmware. Delete the empty folder in Cortex Control for now.')

 else:
  folder(engine,key,action!='libraryCopy');index=b.get('index')
  if type(index) is not int or not 0<=index<256:raise FeatureRejected('Choose a valid preset slot.')
  before=entries(engine,key);source=next((e for e in before if e.index==index and e.name),None)
  if source is None or source.name!=b.get('name'):raise FeatureRejected('The preset changed. Refresh before editing.')
  old=record(before)
  if action=='libraryRename':return rename_stored(engine,key,source,b.get('newName'),before)
  if action in ('libraryMove','libraryCopy'):
   destination=b.get('destination');dest=b.get('destinationFolder',key);folder(engine,dest,True)
   if type(destination) is not int or not 0<=destination<256:raise FeatureRejected('Choose a valid empty destination slot.')
   same=dest.rstrip('/')==key.rstrip('/');target=before if same else entries(engine,dest)
   if any(e.index==destination and e.name for e in target):raise FeatureRejected('Choose an empty destination slot. Existing presets are protected.')
   if action=='libraryCopy':return copy_stored(engine,b,key,source,dest,destination,target)
   if engine.snapshot['folder'].rstrip('/')==key.rstrip('/') and engine.snapshot['position']==index:raise FeatureRejected('Load another preset before moving this one.')
   if not same and any(e.name.casefold()==source.name.casefold() for e in target if e.name):raise FeatureRejected('A preset with that name exists in the destination setlist.')
   if same:
    expected=dict(old);expected[destination]=expected.pop(index);engine.q.move_preset(key,source,destination)
    return confirm(engine,key,lambda items:record(items)==expected,'Preset move was not confirmed.')
   msg=pa.FileMessage(action=pa.MessageAction.MOVE,type=0);msg.folder.key=key;msg.folder.is_factory=False;msg.folder.is_downloads=False;msg.folder.files.add().key=source.key;msg.to_folder.key=dest;msg.to_folder.files.add().index=destination
   expected_source=dict(old);expected_source.pop(index);expected_target=record(target)
   engine.q._t.send(msg)  # A possibly-sent move is never repeated.
   until=time.monotonic()+8
   while True:
    left=entries(engine,key);right=entries(engine,dest);moved=next((e for e in right if e.index==destination and e.name),None);others=record(right);others.pop(destination,None)
    if record(left)==expected_source and moved is not None and moved.name==source.name and moved.instrument==source.instrument and others==expected_target:
     engine.refresh();return listing(engine,dest)
    if time.monotonic()>=until:raise RuntimeError('Cross-setlist move was not confirmed. Nothing was retried; refresh both setlists before editing.')
    time.sleep(.1)
  if action=='libraryDelete':
   if engine.snapshot['folder'].rstrip('/')==key.rstrip('/') and engine.snapshot['position']==index:raise FeatureRejected('Load another preset before deleting this one.')
   expected=dict(old);expected.pop(index);engine.q.delete_preset(key,source)
   return confirm(engine,key,lambda items:record(items)==expected,'Preset deletion was not confirmed.')
  raise FeatureRejected('Unsupported librarian action.')

def specials(engine,kind):
 if kind not in ('favorites','recents'):raise FeatureRejected('Choose Favorites or Recents.')
 if kind=='favorites':items=engine.q.favorites(timeout=6,attempts=2)
 else:
  request_id=engine.q._t.next_request_id();msg=pa.RecentsFavoritesMessage(action=pa.MessageAction.READ,request_id=request_id)
  reply=engine.q._t.await_broadcast(pa.RecentsFavoritesMessage,lambda:engine.q._t.send(msg),timeout=6,match=lambda m:m.HasField('request_id') and m.request_id==request_id);items=reply.items
 return dict(kind=kind,entries=[dict(name=e.name,folder=e.folder_key,folderName=e.folder_name,factory=e.is_factory) for e in items if e.name and e.folder_key])

def extended(engine,b):
 action=b['action']
 if action=='librarySpecial':return specials(engine,b.get('kind'))
 if action=='libraryLocate':
  key=b.get('folder');folder(engine,key);items=[e for e in entries(engine,key) if e.name and e.name==b.get('name')]
  if len(items)!=1:raise FeatureRejected('Preset is missing or its name is ambiguous. Select its exact slot in the setlist.')
  return dict(folder=key,index=items[0].index)
 if action=='libraryFavorite':
  key=b.get('folder');f=folder(engine,key);index=b.get('index');name=b.get('name');favorite=b.get('favorite')
  if type(index) is not int or not 0<=index<256 or type(favorite) is not bool:raise FeatureRejected('Choose an exact preset and favorite state.')
  p=next((e for e in entries(engine,key) if e.index==index and e.name==name and e.name),None)
  if p is None:raise FeatureRejected('Preset changed. Refresh the librarian.')
  existing=specials(engine,'favorites')
  if any(e['name']==name and e['folder'].rstrip('/')==key.rstrip('/') for e in existing['entries'])==favorite:return existing
  from types import SimpleNamespace
  native=SimpleNamespace(name=p.name,folder_key=f['key'],folder_name=f['name'],is_factory=bool(f.get('factory')))
  (engine.q.add_favorite if favorite else engine.q.remove_favorite)(native,verify=True,timeout=4)
  result=specials(engine,'favorites');found=any(e['name']==name and e['folder'].rstrip('/')==key.rstrip('/') for e in result['entries'])
  if found!=favorite:raise RuntimeError('Favorite change was not confirmed. Nothing was retried.')
  return result
 raise FeatureRejected('Unsupported library extension.')

ACTIONS.update({'librarySpecial','libraryLocate','libraryFavorite'})


def copy_stored(engine,b,key,source,dest,destination,target):
 """Explicitly load the saved source, then create/open a verified empty-slot copy.

 Never use the upstream copy_preset/read_preset convenience method: it recalls
 silently and loses native metadata. Reuse the qualified full-payload importer.
 """
 from pedalbridge.qc_engine import preset_files
 import secrets
 name=b.get('copyName')
 if not isinstance(name,str) or not name.strip() or len(name)>60 or re.search(r'[/\\\x00-\x1f]',name):raise FeatureRejected('Enter a valid copy name of1–60 characters without slashes.')
 name=name.strip()
 if any(e.name.casefold()==name.casefold() for e in target if e.name):raise FeatureRejected('That name already exists in the destination setlist.')
 if engine.snapshot.get('dirty') and b.get('discard') is not True:raise FeatureRejected('Save current edits or confirm discarding them before loading and copying the saved preset.')
 if getattr(engine,'file_stage',None):raise FeatureRejected('Finish or cancel the preset file import before copying a preset.')
 engine.q.recall_preset(key,source.index);engine.refresh()
 if engine.snapshot.get('folder','').rstrip('/')!=key.rstrip('/') or engine.snapshot.get('position')!=source.index or engine.preset.name!=source.name:raise RuntimeError('Saved source recall was not confirmed. Nothing was copied.')
 summary=preset_files.validate(engine.preset,{m['id'] for m in engine.catalog});summary['instrument']=int(source.instrument)
 token=secrets.token_hex(16);engine.file_stage=dict(token=token,time=time.monotonic(),preset=engine.preset,summary=summary)
 try:
  return preset_files.command(engine,dict(action='presetFileImport',token=token,folder=dest,position=destination,name=name,discard=True))
 finally:
  if getattr(engine,'file_stage',None) and engine.file_stage['token']==token:engine.file_stage=None


def preset_name(value):
 if not isinstance(value,str) or not value.strip() or len(value)>60 or re.search(r'[/\\\x00-\x1f]',value):raise FeatureRejected('Preset name must contain1–60 characters without slashes.')
 return value.strip()

def favorite_record(value):
 return sorted((e['name'],e['folder'].rstrip('/'),e['folderName'],bool(e['factory'])) for e in value['entries'])

def metadata_identity(entry):
 value=type(entry)();value.CopyFrom(entry)
 for field in ('name','key','old_key','date','date_ms_since_epoch'):value.ClearField(field)
 return value.SerializeToString(deterministic=True)

def rename_stored(engine,key,source,name,before):
 name=preset_name(name)
 if engine.snapshot['folder'].rstrip('/')==key.rstrip('/') and engine.snapshot['position']==source.index:raise FeatureRejected('Load another preset before renaming this one. Unsaved live edits are protected.')
 if any(e.index!=source.index and e.name and e.name.casefold()==name.casefold() for e in before):raise FeatureRejected('That preset name already exists in this setlist.')
 if name==source.name:return listing(engine,key)
 favorites=favorite_record(specials(engine,'favorites'));expected_favorites=sorted((name if n==source.name and f==key.rstrip('/') else n,f,fn,fa) for n,f,fn,fa in favorites)
 old=record(before);old.pop(source.index)
 message=pa.FileMessage(action=pa.MessageAction.UPDATE,type=0);message.folder.key=key;message.folder.is_factory=False;product=message.folder.files.add();product.CopyFrom(source);product.name=name
 engine.q._t.send(message)
 deadline=time.monotonic()+8
 while True:
  items=entries(engine,key);changed=next((e for e in items if e.index==source.index and e.name==name),None);others=record(items);others.pop(source.index,None)
  if changed is not None and metadata_identity(changed)==metadata_identity(source) and others==old and favorite_record(specials(engine,'favorites'))==expected_favorites:
   engine.refresh();return listing(engine,key)
  if time.monotonic()>=deadline:raise RuntimeError('Preset rename or its Favorites reference was not confirmed. Nothing was retried; refresh the librarian.')
  time.sleep(.1)
