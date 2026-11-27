"""Individual preset integrity, bounded staging and empty-slot full import."""
import pathlib,sys,unittest,types,base64,hashlib,json,time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
import test_advanced_features as advanced
from pedalbridge.qc_engine import preset_files as files
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class PresetFilesTests(unittest.TestCase):
 def engine(self):
  b=advanced.AdvancedTests().engine();b.firmware='4.1.1';b.preset.name='Synthetic';b.current=0;b.names={0:'Synthetic'};b.instruments={0:1};b.sent=[];key='/media/p4/Presets/Synthetic';original=b.refresh
  def refresh():original();b.snapshot.update(folder=key,position=b.current,name=b.preset.name,dirty=False,directory=[dict(key=key,name='Synthetic',factory=False,entries=[dict(index=i,name=n,instrument=b.instruments.get(i,0)) for i,n in b.names.items()])])
  b.refresh=refresh;refresh()
  def send(m):
   if m.action==pa.MessageAction.READ:return
   b.sent.append(m);b.current=m.folder.files[0].index;b.names[b.current]=m.folder.files[0].name;b.instruments[b.current]=m.folder.files[0].instrument;b.preset.CopyFrom(m.preset_payload)
  def read(cls,call,timeout,match):
   call();m=pa.FileMessage();m.folder.key=key
   for index in range(256):m.folder.files.add(index=index,name=b.names.get(index,''),instrument=b.instruments.get(index,0),key=key+'/'+str(index)+'.pb' if index in b.names else '')
   assert match(m);return m
  b.q._t=types.SimpleNamespace(send=send,await_broadcast=read);return b,key
 def staged(self,b,document=None):
  document=document or files.export(b)['text'];raw=document.encode();begin=files.command(b,dict(action='presetFileBegin',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()));token=begin['token'];encoded=base64.b64encode(raw).decode()
  for offset in range(0,len(encoded),1024):files.command(b,dict(action='presetFileChunk',token=token,offset=offset,data=encoded[offset:offset+1024]))
  return files.command(b,dict(action='presetFilePreview',token=token))
 def test_export_decode_preserves_entire_native_preset(self):
  b,key=self.engine();file=files.export(b);p,summary=files.decode(file['text'],'4.1.1',{100});self.assertEqual(p,b.preset);self.assertEqual(summary['blocks'],1);self.assertTrue(file['filename'].endswith('.qcpreset'));self.assertEqual(b.sent,[])
 def test_measured_assignment_extension_is_preserved_but_other_unknowns_reject(self):
  from pyquadcortex.protocol.proto import Preset_pb2 as bp
  b,key=self.engine();extension=bp.StompModeAssignment.FromString(bytes((0x20,1)));b.preset.stomp_mode_assignments.add().CopyFrom(extension);doc=files.export(b)['text'];p,summary=files.decode(doc,'4.1.1',{100});self.assertEqual(p.stomp_mode_assignments[0].SerializeToString(),extension.SerializeToString())
  b.preset.MergeFromString(bytes((0x90,3,1)))
  with self.assertRaises(ValueError):files.validate(b.preset,{100})
 def test_chunk_order_bounds_and_expired_tokens_rejected(self):
  b,key=self.engine();stage=files.command(b,dict(action='presetFileBegin',bytes=5,sha256='0'*64))
  for offset,value in [(1,'abcd'),(0,'a'*24577),(0,'$')]:
   with self.assertRaises(ValueError):files.command(b,dict(action='presetFileChunk',token=stage['token'],offset=offset,data=value))
  b.file_stage['time']-=301
  with self.assertRaises(ValueError):files.command(b,dict(action='presetFilePreview',token=stage['token']))
 def test_corrupt_firmware_unknown_models_and_invalid_grid_rejected(self):
  b,key=self.engine();d=json.loads(files.export(b)['text'])
  for bad in [{**d,'sha256':'0'*64},{**d,'firmware':'old'},{**d,'version':True},{**d,'format':'other'}]:
   with self.assertRaises(ValueError):files.decode(json.dumps(bad),'4.1.1',{100})
  with self.assertRaises(ValueError):files.decode(json.dumps(d),'4.1.1',set())
  p=b.preset;p.chains[0].models[0].params[0].param_values[0].float_value=float('nan')
  with self.assertRaises(ValueError):files.validate(p,{100})
 def test_import_only_empty_slot_consumes_token_and_preserves_other_entries(self):
  b,key=self.engine();preview=self.staged(b);result=files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=4,name='Imported',discard=True));self.assertEqual(result['position'],4);self.assertEqual(b.names,{0:'Synthetic',4:'Imported'});self.assertEqual(len(b.sent),1);self.assertEqual(b.instruments[4],1);self.assertIsNone(b.file_stage)
  with self.assertRaises(ValueError):files.command(b,dict(action='presetFileImport',token=preview['token'],folder=key,position=5,name='Replay'))
 def test_occupied_slot_name_collision_and_factory_never_write(self):
  for body in [dict(position=0,name='New'),dict(position=4,name='Synthetic'),dict(position=4,name='bad/name')]:
   b,key=self.engine();p=self.staged(b)
   with self.assertRaises(ValueError):files.command(b,dict(action='presetFileImport',token=p['token'],folder=key,**body))
   self.assertEqual(b.sent,[])
 def test_whole_document_transport_checksum_is_checked_before_preview(self):
  b,key=self.engine();begin=files.command(b,dict(action='presetFileBegin',bytes=3,sha256='0'*64));files.command(b,dict(action='presetFileChunk',token=begin['token'],offset=0,data='YWJj'))
  with self.assertRaises(ValueError):files.command(b,dict(action='presetFilePreview',token=begin['token']))
