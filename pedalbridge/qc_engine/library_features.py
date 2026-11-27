"""Native local preset librarian with exact listings and protected destinations."""
import re,time
from pyquadcortex.protocol.client import USER_SETLIST_ROOT,Setlist
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected

ACTIONS={'libraryBrowse','libraryCreate','libraryDeleteFolder','libraryMove','libraryDelete'}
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
 f=folder(engine,key);return dict(folder=f['key'],name=f['name'],factory=f.get('factory',False),entries=[dict(index=e.index,name=e.name) for e in entries(engine,key)])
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
  folder(engine,key,True);index=b.get('index')
  if type(index) is not int or not 0<=index<256:raise FeatureRejected('Choose a valid preset slot.')
  before=entries(engine,key);source=next((e for e in before if e.index==index and e.name),None)
  if source is None or source.name!=b.get('name'):raise FeatureRejected('The preset changed. Refresh before editing.')
  old=record(before)
  if action=='libraryMove':
   destination=b.get('destination')
   if type(destination) is not int or not 0<=destination<256 or destination in old:raise FeatureRejected('Choose an empty destination slot.')
   expected=dict(old);expected[destination]=expected.pop(index);engine.q.move_preset(key,source,destination)
   return confirm(engine,key,lambda items:record(items)==expected,'Preset move was not confirmed.')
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
