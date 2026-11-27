import pathlib,sys,types,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
from pedalbridge.qc_engine import library_features as lib
import test_library_features as library_tests
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class SpecialTests(unittest.TestCase):
 engine=library_tests.LibraryTests.engine
 def favorite_engine(self):
  b,key,rows,calls=self.engine();saved=[]
  def add(entry,verify,timeout):saved.append(entry);calls.append(('favorite',entry.name))
  def remove(entry,verify,timeout):saved[:]=[e for e in saved if (e.folder_key,e.name)!=(entry.folder_key,entry.name)];calls.append(('unfavorite',entry.name))
  b.q.favorites=lambda timeout,attempts:list(saved);b.q.add_favorite=add;b.q.remove_favorite=remove
  return b,key,rows,calls,saved
 def test_favorite_exact_native_slot_is_idempotent_and_restores_list(self):
  b,key,rows,calls,saved=self.favorite_engine();body=dict(action='libraryFavorite',folder=key,index=1,name='Second',favorite=True);lib.command(b,body);lib.command(b,body);self.assertEqual(sum(c[0]=='favorite' for c in calls),1);self.assertEqual(saved[0].folder_key,key);lib.command(b,{**body,'favorite':False});self.assertEqual(saved,[])
 def test_unknown_or_changed_item_cannot_be_favorited(self):
  b,key,rows,calls,saved=self.favorite_engine()
  with self.assertRaises(ValueError):lib.command(b,dict(action='libraryFavorite',folder=key,index=1,name='Old',favorite=True))
  self.assertEqual(saved,[])
 def test_locate_duplicate_name_never_guesses_slot(self):
  b,key,rows,calls,saved=self.favorite_engine();rows[2]=('Second',key+'/other')
  with self.assertRaisesRegex(ValueError,'ambiguous'):lib.command(b,dict(action='libraryLocate',folder=key,name='Second'))
