"""Targeted directory reads, exact item checks and protected native file operations."""
import sys,pathlib,types,threading,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import library_features as lib
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class LibraryTests(unittest.TestCase):
 def engine(self):
  key='/media/p4/Presets/Synthetic';rows={0:('First',key+'/First.pb'),1:('Second',key+'/Second.pb')};calls=[]
  def read(cls,send,timeout,match):
   send();msg=pa.FileMessage();msg.folder.key=key
   for index in range(256):
    name,file=rows.get(index,('',''));msg.folder.files.add(index=index,name=name,key=file)
   self.assertTrue(match(msg));return msg
  def move(folder,entry,destination):calls.append(('move',entry.index,destination));rows[destination]=rows.pop(entry.index)
  def delete(folder,entry):calls.append(('delete',entry.index));rows.pop(entry.index)
  b=types.SimpleNamespace(q=types.SimpleNamespace(_t=types.SimpleNamespace(await_broadcast=read,send=lambda msg:calls.append(('read',msg))),move_preset=move,delete_preset=delete),snapshot=dict(folder=key,position=0,directory=[dict(key=key,name='Synthetic',factory=False)]),refresh=lambda:None)
  return b,key,rows,calls
 def test_targeted_read_addresses_only_selected_setlist_and_requires_all_slots(self):
  b,key,rows,calls=self.engine();data=lib.command(b,dict(action='libraryBrowse',folder=key));self.assertEqual(len(data['entries']),256);self.assertEqual(calls[0][1].folder.key,key)
 def test_occupied_or_stale_source_never_emits_a_move(self):
  b,key,rows,calls=self.engine()
  for args in [dict(name='First',destination=1),dict(name='Old name',destination=5)]:
   with self.assertRaises(ValueError):lib.command(b,dict(action='libraryMove',folder=key,index=0,**args))
  self.assertFalse(any(c[0]=='move' for c in calls))
 def test_move_confirms_complete_listing_with_other_presets_unchanged(self):
  b,key,rows,calls=self.engine();lib.command(b,dict(action='libraryMove',folder=key,index=1,name='Second',destination=5));self.assertEqual(rows[0][0],'First');self.assertEqual(rows[5][0],'Second');self.assertEqual(sum(c[0]=='move' for c in calls),1)
 def test_delete_refuses_loaded_preset_and_only_deletes_exact_listed_item(self):
  b,key,rows,calls=self.engine()
  with self.assertRaises(ValueError):lib.command(b,dict(action='libraryDelete',folder=key,index=0,name='First'))
  lib.command(b,dict(action='libraryDelete',folder=key,index=1,name='Second'));self.assertEqual(set(rows),{0});self.assertEqual(sum(c[0]=='delete' for c in calls),1)
 def test_factory_unknown_and_unqualified_folder_delete_reject_before_write(self):
  b,key,rows,calls=self.engine();b.snapshot['directory'][0]['factory']=True
  for action in ('libraryMove','libraryDelete','libraryDeleteFolder'):
   with self.assertRaises(ValueError):lib.command(b,dict(action=action,folder=key,index=1,name='Second',destination=5))
  with self.assertRaises(ValueError):lib.command(b,dict(action='libraryBrowse',folder='/arbitrary/path'))
  self.assertEqual(calls,[])
 def test_setlist_name_cannot_escape_native_user_root(self):
  b,key,rows,calls=self.engine()
  for name in ('../owner','bad/name','bad\\name','', 'a'*41):
   with self.assertRaises(ValueError):lib.command(b,dict(action='libraryCreate',name=name))
  self.assertEqual(calls,[])
 def test_move_loaded_source_rejects_before_native_write(self):
  b,key,rows,calls=self.engine()
  with self.assertRaisesRegex(ValueError,'Load another'):lib.command(b,dict(action='libraryMove',folder=key,index=0,name='First',destination=7))
  self.assertFalse(any(c[0]=='move' for c in calls))
 def test_copy_preserves_complete_payload_and_instrument_in_empty_slot(self):
  import test_preset_files as pf
  from pedalbridge.qc_engine.editor_features import fingerprint
  b,key=pf.PresetFilesTests().engine();key=b.snapshot['folder'];b.file_stage=None;original=fingerprint(b);recalls=[]
  def recall(folder,index):recalls.append((folder,index));b.current=index
  b.q.recall_preset=recall
  result=lib.command(b,dict(action='libraryCopy',folder=key,index=0,name='Synthetic',destination=2,copyName='Synthetic copy'))
  self.assertEqual(result['position'],2);self.assertEqual(result['name'],'Synthetic copy');self.assertEqual(b.instruments[2],1);self.assertEqual(b.names[0],'Synthetic');self.assertEqual(len(recalls),1);self.assertIsNone(b.file_stage)
  b.preset.name='Synthetic';self.assertEqual(fingerprint(b),original)
 def test_copy_guards_before_any_recall(self):
  import test_preset_files as pf
  b,key=pf.PresetFilesTests().engine();key=b.snapshot['folder'];recalls=[];b.q.recall_preset=lambda *a:recalls.append(a);body=dict(action='libraryCopy',folder=key,index=0,name='Synthetic',destination=2,copyName='Copy')
  for patch in [dict(copyName='bad/name'),dict(copyName='bad\\name'),dict(copyName='bad\x00name'),dict(copyName='Synthetic'),dict(destination=0),dict(name='stale')]:
   with self.assertRaises(ValueError):lib.command(b,{**body,**patch})
  b.snapshot['dirty']=True
  with self.assertRaisesRegex(ValueError,'Save current'):lib.command(b,body)
  b.snapshot['dirty']=False;b.file_stage={'token':'already staged'}
  with self.assertRaisesRegex(ValueError,'Finish or cancel'):lib.command(b,body)
  self.assertEqual(recalls,[]);self.assertEqual(b.sent,[])
 def cross_engine(self,ignore=False):
  b,key,rows,calls=self.engine();dest='/media/p4/Presets/Other';all_rows={key:rows,dest:{3:('Keep',dest+'/Keep.pb')}};b.snapshot['directory'].append(dict(key=dest,name='Other',factory=False))
  def read(cls,send,timeout,match):
   previous=len(calls);send();msg=pa.FileMessage();msg.folder.key=calls[-1][1].folder.key
   for i in range(256):
    name,file=all_rows[msg.folder.key].get(i,('',''));msg.folder.files.add(index=i,name=name,key=file,instrument=1)
   self.assertTrue(match(msg));return msg
  def send(msg):
   calls.append(('read' if msg.action==pa.MessageAction.READ else 'send',msg))
   if msg.action==pa.MessageAction.MOVE and not ignore:
    source=all_rows[msg.folder.key];index=next(i for i,v in source.items() if v[1]==msg.folder.files[0].key);name,file=source.pop(index);all_rows[msg.to_folder.key][msg.to_folder.files[0].index]=(name,msg.to_folder.key+'/'+name+'.pb')
  b.q._t.await_broadcast=read;b.q._t.send=send;return b,key,dest,all_rows,calls
 def test_cross_folder_move_preserves_other_listings_and_instrument(self):
  b,key,dest,rows,calls=self.cross_engine();result=lib.command(b,dict(action='libraryMove',folder=key,index=1,name='Second',destinationFolder=dest,destination=4));self.assertEqual(rows[key],{0:('First',key+'/First.pb')});self.assertEqual(rows[dest][3][0],'Keep');self.assertEqual(next(e for e in result['entries'] if e['index']==4)['instrument'],1);self.assertEqual(sum(c[0]=='send' for c in calls),1)
 def test_unconfirmed_cross_move_is_not_replayed(self):
  from unittest.mock import patch
  b,key,dest,rows,calls=self.cross_engine(ignore=True)
  with patch.object(lib.time,'monotonic',side_effect=[0,9]):
   with self.assertRaisesRegex(RuntimeError,'Nothing was retried'):lib.command(b,dict(action='libraryMove',folder=key,index=1,name='Second',destinationFolder=dest,destination=4))
  self.assertEqual(sum(c[0]=='send' for c in calls),1)
