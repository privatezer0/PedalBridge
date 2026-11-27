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
