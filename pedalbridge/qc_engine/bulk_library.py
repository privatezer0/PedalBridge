"""Previewed, connection-local librarian batches: one confirmed write per step."""
import secrets,time
from pedalbridge.qc_engine import library_features as lib
from pedalbridge.qc_engine.editor_features import FeatureRejected,fingerprint
ACTIONS={'libraryBatchPreview','libraryBatchStep','libraryBatchState','libraryBatchCancel'}
KINDS={'rename','copy','move','delete','favorite','unfavorite'}
MAX_ITEMS=32

def live(engine):
 s=engine.snapshot
 return (s.get('folder','').rstrip('/'),s.get('position'),getattr(engine,'scene',0),bool(s.get('dirty')),fingerprint(engine))

def view(plan):
 return dict(folder=plan['folder'],destinationFolder=plan['destinationFolder'],token=plan['token'],kind=plan['kind'],phase=plan['phase'],completed=plan['completed'],total=len(plan['items']),items=[{k:v for k,v in e.items() if k!='identity'} for e in plan['items']],needsDiscard=plan['needsDiscard'],message=plan.get('message',''))

def current(engine,b):
 p=getattr(engine,'library_batch',None)
 if not p or p['token']!=b.get('token') or time.monotonic()>p['expires']:raise FeatureRejected('Batch preview expired or changed. Review a new preview; nothing was resent.')
 return p

def preview(engine,b):
 kind=b.get('kind');selected=b.get('items');key=b.get('folder')
 if kind not in KINDS or not isinstance(selected,list) or not 1<=len(selected)<=MAX_ITEMS:raise FeatureRejected('Choose1–32 presets and a supported bulk action.')
 engine.refresh();lib.folder(engine,key,kind not in ('copy','favorite','unfavorite'));source=lib.entries(engine,key)
 items=[];indexes=set()
 for item in selected:
  if not isinstance(item,dict) or type(item.get('index')) is not int or not 0<=item['index']<256 or item['index'] in indexes:raise FeatureRejected('Choose distinct exact preset slots.')
  entry=next((e for e in source if e.index==item['index'] and e.name and e.name==item.get('name')),None)
  if entry is None:raise FeatureRejected('A selected preset changed. Refresh the librarian.')
  if kind in ('rename','move','delete') and engine.snapshot['folder'].rstrip('/')==key.rstrip('/') and engine.snapshot['position']==entry.index:raise FeatureRejected('Load another preset before renaming, moving or deleting a selected live preset.')
  indexes.add(entry.index);items.append(dict(index=entry.index,name=entry.name,instrument=int(entry.instrument),identity=entry.SerializeToString(deterministic=True),status='pending',**({'newName':lib.preset_name(item.get('newName'))} if kind=='rename' else {})))
 dest=b.get('destinationFolder',key);target=source
 if kind in ('copy','move'):
  lib.folder(engine,dest,True);target=source if key.rstrip('/')==dest.rstrip('/') else lib.entries(engine,dest)
  start=b.get('start',0)
  if type(start) is not int or not 0<=start<256:raise FeatureRejected('Choose a valid starting destination slot.')
  free=[e.index for e in target if not e.name and e.index>=start]
  if len(free)<len(items):raise FeatureRejected('There are not enough empty slots at or after the starting slot. Nothing was changed.')
  if kind=='copy' and getattr(engine,'file_stage',None):raise FeatureRejected('Finish or cancel the preset file import before copying presets.')
  taken={e.name.casefold() for e in target if e.name}
  for e,position in zip(items,sorted(free)):
   e['destination']=position
   if kind=='copy':
    base=e['name'][:45]+' copy';name=base;n=2
    while name.casefold() in taken:name=base+' '+str(n);n+=1
    e['newName']=lib.preset_name(name);taken.add(name.casefold())
   elif key.rstrip('/')!=dest.rstrip('/'):
    if e['name'].casefold() in taken:raise FeatureRejected('A destination preset name conflicts with this move. Nothing was changed.')
    taken.add(e['name'].casefold())
 if kind=='rename':
  names=set()
  for e in items:
   folded=e['newName'].casefold()
   if folded in names or any(p.name and p.index!=e['index'] and p.name.casefold()==folded for p in source):raise FeatureRejected('Renamed presets would have duplicate or existing names. Nothing was changed.')
   names.add(folded)
 p=dict(token=secrets.token_hex(16),kind=kind,folder=key,destinationFolder=dest,items=items,cursor=0,completed=0,phase='ready',expires=time.monotonic()+600,expected=live(engine),needsDiscard=kind=='copy' and bool(engine.snapshot.get('dirty')))
 engine.library_batch=p;return view(p)

def command(engine,b):
 if b['action']=='libraryBatchPreview':return preview(engine,b)
 p=current(engine,b)
 if b['action']=='libraryBatchState':return view(p)
 if b['action']=='libraryBatchCancel':
  if p['phase'] not in ('complete','stopped'):p['phase']='cancelled';p['message']='Stopped after '+str(p['completed'])+' confirmed actions. Completed changes remain.'
  return view(p)
 if b['action']!='libraryBatchStep':raise FeatureRejected('Unsupported bulk operation.')
 if p['phase']!='ready' or type(b.get('step')) is not int or b['step']!=p['cursor']:raise FeatureRejected('That batch step was already used or is no longer available. Nothing was resent.')
 e=p['items'][p['cursor']]
 if live(engine)!=p['expected']:p['phase']='stopped';p['message']='The live tone changed. No further actions were sent.';raise FeatureRejected(p['message'])
 fresh=next((v for v in lib.entries(engine,p['folder']) if v.index==e['index']),None)
 if fresh is None or fresh.SerializeToString(deterministic=True)!=e['identity']:p['phase']='stopped';p['message']='A selected preset changed. No further actions were sent.';raise FeatureRejected(p['message'])
 if p['needsDiscard'] and p['cursor']==0 and b.get('discard') is not True:raise FeatureRejected('Confirm discarding the current edits before loading saved copies.')
 # Consume before a possibly-sent write; stale/repeated requests cannot replay it.
 step=p['cursor'];p['cursor']+=1;p['phase']='running';e['status']='unconfirmed'
 kind=p['kind'];body=dict(folder=p['folder'],index=e['index'],name=e['name'])
 try:
  if kind in ('favorite','unfavorite'):lib.command(engine,dict(body,action='libraryFavorite',favorite=kind=='favorite'))
  else:
   action={'rename':'libraryRename','copy':'libraryCopy','move':'libraryMove','delete':'libraryDelete'}[kind]
   body.update(action=action)
   if kind=='rename':body['newName']=e['newName']
   if kind in ('copy','move'):body.update(destinationFolder=p['destinationFolder'],destination=e['destination'])
   if kind=='copy':body.update(copyName=e['newName'],discard=True)
   lib.command(engine,body)
  engine.refresh();e['status']='confirmed';p['completed']+=1;p['expected']=live(engine);p['phase']='complete' if p['completed']==len(p['items']) else 'ready'
  p['message']=str(p['completed'])+' of '+str(len(p['items']))+' actions confirmed.'
  return {**engine.snapshot,'batch':view(p)}
 except Exception as error:
  p['phase']='stopped';p['message']=str(p['completed'])+' actions confirmed; step '+str(step+1)+' stopped: '+str(error)+' Nothing was replayed.'
  raise RuntimeError(p['message']) from error
