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
