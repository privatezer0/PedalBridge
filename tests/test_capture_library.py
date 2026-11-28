"""Capture pagination, native identity, reset ordering and folder preservation."""
import pathlib,sys,types,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
import test_advanced_features as advanced
from pedalbridge.qc_engine import capture_library as c
from pyquadcortex.protocol.proto import Preset_pb2 as bp,ProductionAutomation_pb2 as pa
class CaptureTests(unittest.TestCase):
 def engine(self):
  b=advanced.AdvancedTests().engine();m=b.preset.chains[0].models[0];m.hash=14000
  m.params.add(index=5).param_values.add(string_value='old');m.params.add(index=2,expression=1,expression_min=.11,expression_max=.73).param_values.add(float_value=.5);b.catalog=[dict(id=14000),dict(id=14001)]
  root=pa.FolderInfo(key=c.ROOT,name='Captures Library');
  for i in range(120):root.files.add(key=f'{i:064x}',name=f'Capture {i:03}',author='Synth' if i%2 else 'Guitar',version='2' if i%2 else '1',instrument=2 if i%2 else 1,is_readonly=i!=0)
  b.capture_cache=None;b.folders_test={c.ROOT:root,'1_q':pa.FolderInfo(key='1_q',name='My Captures',parent_key=c.ROOT),c.DOWNLOADS:pa.FolderInfo(key=c.DOWNLOADS,is_downloads=True),'5_q':pa.FolderInfo(key='5_q',name='Folder',parent_key='1_q')};b.folders_test['1_q'].files.add(key=root.files[0].key);b.capture_folders={k:v for k,v in b.folders_test.items()};b.sent=[];b.operations=[]
  def send(m):
   b.sent.append(m)
   if m.action in (pa.MessageAction.MOVE,pa.MessageAction.COPY):
    src=b.folders_test[m.folder.key];dst=b.folders_test[m.to_folder.key];e=next(e for e in src.files if e.key==m.folder.files[0].key);dst.files.add().CopyFrom(e)
    if m.action==pa.MessageAction.MOVE:
     index=next(i for i,x in enumerate(src.files) if x.key==e.key);del src.files[index]
  def read(cls,do,timeout,match):
   do();m=b.sent[-1];r=pa.FileMessage(action=pa.MessageAction.UPDATE,type=2,request_id=m.request_id);r.folder.CopyFrom(b.folders_test[m.folder.key]);assert match(r);return r
  b.q._t=types.SimpleNamespace(next_request_id=lambda:5,await_broadcast=read,send=send)
  def load(cell,entry):
   b.operations.append('load');m.params[0].param_values[0].float_value=0
   m.params[1].param_values[0].string_value=entry.key+entry.name
  b.q.set_capture=load;original_write=b.q.write_preset
  def write(p):
   b.operations.append('restore')
   for row in p.chains:
    for patch in row.models:
     dest=b.preset.chains[row.row].models[patch.column]
     for prm in patch.params:
      target=next(v for i,v in enumerate(dest.params) if (v.index if v.HasField('index') else i)==prm.index);target.CopyFrom(prm)
   for row in p.bypass:
    for cb in row.colBypass:b.preset.bypass[row.row].colBypass[cb.column].CopyFrom(cb)
  b.q.write_preset=write;b.refresh();return b
 def test_folder_discovery_resolves_partial_metadata_and_excludes_shared_ir_ids(self):
  b=self.engine();b.folders_test['2_q']=pa.FolderInfo(key='2_q',name='My IRs',parent_key='local_ir_root');b.capture_folders['2_q']=pa.FolderInfo(key='2_q',name='My IRs');b.capture_folders['5_q']=pa.FolderInfo(key='5_q',name='Folder')
  b.q._t.collect=lambda cls,send,seconds,match:[]
  result=c.command(b,dict(action='captureFolders'));keys={f['key'] for f in result['folders']};self.assertIn('5_q',keys);self.assertNotIn('2_q',keys);self.assertEqual(b.capture_folders['5_q'].parent_key,'1_q')
 def test_user_folder_hash_references_are_joined_to_full_root_metadata(self):
  b=self.engine();r=c.command(b,dict(action='captureLibrary',folder='1_q'));self.assertEqual(r['total'],1);self.assertEqual(r['entries'][0]['name'],'Capture 000');self.assertEqual(len(b.folders_test['1_q'].files[0].ListFields()),1)
 def test_local_downloads_join_all_captures_without_cloud_or_duplicates(self):
  b=self.engine();d=b.folders_test[c.DOWNLOADS];d.files.add(key='f'*64,name='Downloaded Capture',version='2',author='Other owner',is_readonly=True);d.files.add().CopyFrom(b.folders_test[c.ROOT].files[0]);result=c.command(b,dict(action='captureLibrary',folder=c.ROOT,query='Downloaded'));self.assertEqual(result['total'],1);self.assertEqual(result['libraryTotal'],121);self.assertEqual(result['entries'][0]['sourceFolder'],c.DOWNLOADS);self.assertFalse(result['downloadsUnavailable']);self.assertTrue(all(m.action==pa.MessageAction.READ and not m.folder.is_cloud for m in b.sent))
 def test_bounded_sorted_pages_query_author_version_origin_instrument(self):
  b=self.engine();r=c.command(b,dict(action='captureLibrary'));self.assertEqual(r['total'],120);self.assertEqual(len(r['entries']),48)
  r=c.command(b,dict(action='captureLibrary',query='guitar',version='1',instrument=1,origin='factory',offset=48));self.assertEqual(r['total'],59);self.assertEqual(len(r['entries']),11);self.assertEqual(len(b.sent),2)
  for query in [dict(offset=-1),dict(version='3'),dict(instrument=100),dict(query='x'*121)]:
   with self.assertRaises(ValueError):c.command(b,dict(action='captureLibrary',**query))
 def test_load_once_then_restore_all_numeric_scene_expression_bypass_values(self):
  b=self.engine();original=bp.Model();original.CopyFrom(b.preset.chains[0].models[0]);cb=bp.ColBypass();cb.CopyFrom(b.preset.bypass[0].colBypass[0]);e=b.folders_test[c.ROOT].files[2]
  c.command(b,dict(action='captureAssign',row=0,col=0,key=e.key,name=e.name,context=dict(model=14000)))
  expected=bp.Model();expected.CopyFrom(original);expected.params[1].param_values[0].string_value=e.key+e.name
  self.assertEqual(b.preset.chains[0].models[0],expected);self.assertEqual(b.preset.bypass[0].colBypass[0],cb);self.assertEqual(b.operations,['load','restore'])
 def test_stale_unknown_other_version_or_effect_cannot_replace_existing_block(self):
  b=self.engine();e=b.folders_test[c.ROOT].files[1]
  for key,name,model in [(e.key,e.name,14000),('bad',e.name,14000),(e.key,'stale',14000),(e.key,e.name,200)]:
   with self.assertRaises(ValueError):c.command(b,dict(action='captureAssign',row=0,col=0,key=key,name=name,context=dict(model=model)))
  self.assertEqual(b.operations,[])
 def test_folder_copy_and_move_preserve_complete_records_never_delete_audio(self):
  b=self.engine();e=b.folders_test[c.ROOT].files[0];before=b.folders_test['1_q'].files[0].SerializeToString()
  c.command(b,dict(action='captureCopy',folder='1_q',destinationFolder='5_q',key=e.key,name=e.name));self.assertEqual(b.folders_test['1_q'].files[0].SerializeToString(),before)
  b.folders_test['6_q']=pa.FolderInfo(key='6_q',name='Other',parent_key='1_q');b.capture_folders['6_q']=b.folders_test['6_q']
  c.command(b,dict(action='captureMove',folder='5_q',destinationFolder='6_q',key=e.key,name=e.name));self.assertEqual(len(b.folders_test['5_q'].files),0);self.assertEqual(b.folders_test['6_q'].files[0].SerializeToString(),before)
  writes=[m for m in b.sent if m.action!=pa.MessageAction.READ];self.assertEqual(len(writes),2);self.assertTrue(all(m.type==2 and not m.delete_from_library for m in writes))
 def test_root_factory_duplicate_and_changed_names_protected(self):
  b=self.engine();e=b.folders_test[c.ROOT].files[0]
  for args in [dict(folder=c.ROOT,destinationFolder='5_q',name=e.name),dict(folder='1_q',destinationFolder=c.ROOT,name=e.name),dict(folder='1_q',destinationFolder='5_q',name='changed')]:
   with self.assertRaises(ValueError):c.command(b,dict(action='captureMove',key=e.key,**args))
  self.assertFalse(any(m.action!=pa.MessageAction.READ for m in b.sent))
