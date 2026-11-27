"""Bulk plans preflight completely, bind tone/entries and never replay steps."""
import pathlib,sys,types,threading,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import bulk_library as bulk,library_features as lib
from pedalbridge.qc_engine.backend import Backend
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
class BulkTests(unittest.TestCase):
 def engine(self):
  b=Backend.__new__(Backend);key='/media/p4/Presets/Synthetic';other='/media/p4/Presets/Other';b.current=(key,0);b.dirty=False;b.scene=0;b.file_stage=None;b.library_batch=None;b.catalog=[dict(id=100)];b.favorites=[];b.calls=[];b.folders={key:{},other:{}};b.folder_lock=threading.RLock()
  for i,name in enumerate(['Owner','Source One','Source Two']):
   p=bp.BinaryPreset(name=name);p.chains.add(row=0).models.add(column=0,hash=100);b.folders[key][i]=dict(preset=p,instrument=i)
  def clone(p):return bp.BinaryPreset.FromString(p.SerializeToString())
  b.preset=clone(b.folders[key][0]['preset'])
  def refresh():b.snapshot=dict(connected=True,folder=b.current[0],position=b.current[1],name=b.preset.name,dirty=b.dirty,rows=[],directory=[dict(key=k,name=k.rsplit('/',1)[-1],factory=False) for k in b.folders])
  b.refresh=refresh;refresh()
  def entry(folder,i):
   v=b.folders[folder].get(i);return pa.ProductData(index=i,name=v['preset'].name if v else '',key=folder+'/'+v['preset'].name+'.pb' if v else '',instrument=v['instrument'] if v else 0,tags=['Synthetic tag'] if v else [],description='Synthetic details' if v else '')
  def locate(folder,path):return next(i for i in b.folders[folder] if entry(folder,i).key==path)
  def send(m):
   if m.action==pa.MessageAction.READ:b.read_key=m.folder.key;return
   b.calls.append(m)
   key=m.folder.key
   if m.action==pa.MessageAction.UPDATE:
    v=m.folder.files[0];i=locate(key,v.key);old=b.folders[key][i]['preset'].name;b.folders[key][i]['preset'].name=v.name
    for f in b.favorites:
     if f.folder_key==key and f.name==old:f.name=v.name
   if m.action==pa.MessageAction.CREATE:
    v=m.folder.files[0];b.folders[key][v.index]=dict(preset=clone(m.preset_payload),instrument=v.instrument);b.current=(key,v.index);b.preset=clone(m.preset_payload);b.dirty=False
   if m.action==pa.MessageAction.MOVE:
    i=locate(key,m.folder.files[0].key);b.folders[m.to_folder.key][m.to_folder.files[0].index]=b.folders[key].pop(i)
  def read(cls,sendfn,timeout,match):
   sendfn();m=pa.FileMessage();m.folder.key=b.read_key
   for i in range(256):m.folder.files.add().CopyFrom(entry(b.read_key,i))
   assert match(m);return m
  def recall(key,i):b.current=(key,i);b.preset=clone(b.folders[key][i]['preset']);b.dirty=False
  def move(key,e,dest):m=pa.FileMessage(action=pa.MessageAction.MOVE);m.folder.key=key;m.folder.files.add(key=e.key);m.to_folder.key=key;m.to_folder.files.add(index=dest);send(m)
  def delete(key,e):b.calls.append(('delete',key,e.index));b.folders[key].pop(e.index)
  def fav(v,verify,timeout):b.calls.append(('favorite',v.name));b.favorites.append(types.SimpleNamespace(**vars(v)))
  def unfav(v,verify,timeout):b.calls.append(('unfavorite',v.name));b.favorites[:]=[f for f in b.favorites if (f.name,f.folder_key)!=(v.name,v.folder_key)]
  b.q=types.SimpleNamespace(_t=types.SimpleNamespace(send=send,await_broadcast=read),recall_preset=recall,move_preset=move,delete_preset=delete,favorites=lambda **kw:b.favorites,add_favorite=fav,remove_favorite=unfav)
  return b,key,other
 def plan(self,b,key,kind,**kw):return bulk.command(b,dict(action='libraryBatchPreview',folder=key,kind=kind,items=[dict(index=i,name=b.folders[key][i]['preset'].name,**({'newName':'Renamed '+str(i)} if kind=='rename' else {})) for i in (1,2)],**kw))
 def step(self,b,p,i):return bulk.command(b,dict(action='libraryBatchStep',token=p['token'],step=i,discard=True))
 def test_preview_has_no_writes_and_copy_skips_occupied_slots(self):
  b,key,other=self.engine();p=self.plan(b,key,'copy',start=1);self.assertEqual(b.calls,[]);self.assertEqual([v['destination'] for v in p['items']],[3,4]);self.assertEqual([v['newName'] for v in p['items']],['Source One copy','Source Two copy'])
 def test_rename_keeps_native_payload_instrument_and_favorites_reference(self):
  b,key,other=self.engine();lib.command(b,dict(action='libraryFavorite',folder=key,index=1,name='Source One',favorite=True));b.calls.clear();before=b.folders[key][1]['preset'].SerializeToString();p=self.plan(b,key,'rename');self.step(b,p,0);self.step(b,p,1);self.assertEqual(b.folders[key][1]['instrument'],1);self.assertEqual(b.favorites[0].name,'Renamed 1');self.assertEqual(len(b.calls),2);self.assertEqual(list(b.calls[0].folder.files[0].tags),['Synthetic tag']);self.assertEqual(b.calls[0].folder.files[0].description,'Synthetic details');b.folders[key][1]['preset'].name='Source One';self.assertEqual(b.folders[key][1]['preset'].SerializeToString(),before)
 def test_copy_preserves_both_source_payloads_and_tags(self):
  b,key,other=self.engine();p=self.plan(b,key,'copy',destinationFolder=other);self.step(b,p,0);result=self.step(b,p,1);self.assertEqual(result['batch']['phase'],'complete');self.assertEqual(result['batch']['completed'],2)
  for i,j in [(1,0),(2,1)]:
   old=b.folders[key][i];copy=b.folders[other][j];self.assertEqual(copy['instrument'],old['instrument']);p=bp.BinaryPreset();p.CopyFrom(copy['preset']);p.name=old['preset'].name;self.assertEqual(p.SerializeToString(),old['preset'].SerializeToString())
 def test_move_and_delete_are_confirmed_and_live_owner_unchanged(self):
  b,key,other=self.engine();owner=b.preset.SerializeToString();p=self.plan(b,key,'move',destinationFolder=other);self.step(b,p,0);self.step(b,p,1);self.assertEqual(set(b.folders[key]),{0});self.assertEqual(b.preset.SerializeToString(),owner)
  p=bulk.command(b,dict(action='libraryBatchPreview',folder=other,kind='delete',items=[dict(index=i,name=v['preset'].name) for i,v in b.folders[other].items()]));self.step(b,p,0);self.step(b,p,1);self.assertFalse(b.folders[other]);self.assertEqual(b.preset.SerializeToString(),owner)
 def test_favorite_and_unfavorite_batches_restore_exact_list(self):
  b,key,other=self.engine()
  for kind in ['favorite','unfavorite']:
   p=self.plan(b,key,kind);self.step(b,p,0);self.step(b,p,1)
  self.assertEqual(b.favorites,[])
 def test_all_selection_validation_happens_before_writes(self):
  b,key,other=self.engine()
  cases=[dict(items=[]),dict(items=[dict(index=1,name='Source One')]*2),dict(items=[dict(index=1,name='stale')]),dict(items=[dict(index=0,name='Owner')]),dict(items=[dict(index=1,name='Source One',newName='Source Two')]),dict(items=[dict(index=1,name='Source One',newName='bad/name')])]
  for args in cases:
   with self.assertRaises(ValueError):bulk.command(b,dict(action='libraryBatchPreview',folder=key,kind='rename',**args))
  with self.assertRaises(ValueError):self.plan(b,key,'copy',start=255)
  self.assertEqual(b.calls,[])
 def test_live_tone_change_or_stale_source_stops_before_write(self):
  for change in ['tone','source']:
   b,key,other=self.engine();p=self.plan(b,key,'rename')
   if change=='tone':b.preset.description.append('External edit')
   else:b.folders[key][1]['instrument']=5
   with self.assertRaisesRegex(ValueError,'changed'):self.step(b,p,0)
   self.assertEqual(b.calls,[]);self.assertEqual(b.library_batch['phase'],'stopped')
 def test_step_replay_and_cancel_never_write_again(self):
  b,key,other=self.engine();p=self.plan(b,key,'rename');self.step(b,p,0);count=len(b.calls)
  with self.assertRaises(ValueError):self.step(b,p,0)
  stopped=bulk.command(b,dict(action='libraryBatchCancel',token=p['token']));self.assertEqual(stopped['completed'],1)
  with self.assertRaises(ValueError):self.step(b,p,1)
  self.assertEqual(len(b.calls),count)
 def test_uncertain_step_is_consumed_and_reports_partial_completion(self):
  b,key,other=self.engine();p=self.plan(b,key,'rename');self.step(b,p,0)
  with patch.object(lib,'command',side_effect=RuntimeError('Unconfirmed write')) as send:
   with self.assertRaisesRegex(RuntimeError,'1 actions confirmed'):self.step(b,p,1)
   with self.assertRaises(ValueError):self.step(b,p,1)
   self.assertEqual(send.call_count,1)
  report=bulk.command(b,dict(action='libraryBatchState',token=p['token']));self.assertEqual(report['phase'],'stopped');self.assertEqual(report['items'][1]['status'],'unconfirmed')
 def test_token_expiry_and_unknown_tokens_do_not_access_a_device(self):
  b,key,other=self.engine();p=self.plan(b,key,'delete');b.library_batch['expires']=0
  for token in (p['token'],'unknown'):
   with self.assertRaises(ValueError):bulk.command(b,dict(action='libraryBatchStep',token=token,step=0))
  self.assertEqual(b.calls,[])
 def test_loaded_factory_and_invalid_rename_cannot_write(self):
  b,key,other=self.engine()
  for name in ('', 'x'*61, 'bad/name', 'bad\\name', 'bad\x00name','Source Two'):
   with self.assertRaises(ValueError):lib.command(b,dict(action='libraryRename',folder=key,index=1,name='Source One',newName=name))
  b.q.recall_preset(key,1);b.refresh()
  with self.assertRaisesRegex(ValueError,'Load another'):lib.command(b,dict(action='libraryRename',folder=key,index=1,name='Source One',newName='New'))
  b.snapshot['directory'][0]['factory']=True
  with self.assertRaisesRegex(ValueError,'Factory'):lib.command(b,dict(action='libraryRename',folder=key,index=2,name='Source Two',newName='New'))
  self.assertEqual(b.calls,[])
 def test_over_limit_and_unknown_folder_previews_cannot_write(self):
  b,key,other=self.engine()
  for args in [dict(items=[dict(index=i,name='N') for i in range(33)]),dict(folder='/outside',items=[dict(index=1,name='Source One')])]:
   with self.assertRaises(ValueError):bulk.command(b,dict(dict(action='libraryBatchPreview',folder=key,kind='delete'),**args))
  self.assertEqual(b.calls,[])
 def test_dirty_copy_requires_confirmation_before_first_native_write(self):
  b,key,other=self.engine();b.dirty=True;b.refresh();p=self.plan(b,key,'copy',destinationFolder=other);self.assertTrue(p['needsDiscard'])
  with self.assertRaisesRegex(ValueError,'Confirm discarding'):bulk.command(b,dict(action='libraryBatchStep',token=p['token'],step=0))
  self.assertEqual(b.calls,[]);self.assertEqual(b.library_batch['cursor'],0);self.step(b,p,0);self.assertEqual(len(b.calls),1)
 def test_destination_race_stops_without_overwriting(self):
  b,key,other=self.engine();p=self.plan(b,key,'copy',destinationFolder=other);b.folders[other][0]=dict(preset=bp.BinaryPreset(name='New owner preset'),instrument=1)
  with self.assertRaisesRegex(RuntimeError,'0 actions confirmed'):self.step(b,p,0)
  self.assertEqual(b.folders[other][0]['preset'].name,'New owner preset');self.assertEqual(b.calls,[])
