"""Measured WAV layout, duplicate preservation, bounded staging and honest source export."""
import base64,json,io,math,pathlib,struct,sys,tempfile,types,unittest,wave
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]));sys.path.insert(0,'third_party/pyquadcortex')
import test_advanced_features as advanced
from pedalbridge.qc_engine import ir_files as ir
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
class IRFileTests(unittest.TestCase):
 def source(self,frames=2048,rate=48000,channels=1):
  out=io.BytesIO()
  with wave.open(out,'wb') as w:w.setnchannels(channels);w.setsampwidth(2);w.setframerate(rate);w.writeframes(struct.pack('<h',1234)*frames*channels)
  return out.getvalue()
 def engine(self):
  b=advanced.AdvancedTests().engine();b.private=pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()));b.ir_device='a'*64;b.ir_stage=None;b.items=[];b.sent=[];b.q.list_irs=lambda timeout:list(b.items)
  def send(m):
   b.sent.append(m);b.items.append(pa.ProductData(key=ir.decode_wav(self.source())['key'],name=m.folder.files[0].name))
  def wait(cls,action,timeout,match):action();r=pa.FileMessage(request_id=1);r.folder.key=ir.ROOT;return r
  b.q._t=types.SimpleNamespace(next_request_id=lambda:1,send=send,await_broadcast=wait);return b
 def preview(self,b,raw=None):
  raw=raw or self.source();s=ir.command(b,dict(action='irFileBegin',bytes=len(raw),sha256=ir.digest(raw)));token=s['token'];enc=base64.b64encode(raw).decode()
  for offset in range(0,len(enc),12288):ir.command(b,dict(action='irFileChunk',token=token,offset=offset,data=enc[offset:offset+12288]))
  return ir.command(b,dict(action='irFilePreview',token=token))
 def test_float_wire_layout_and_native_unpadded_digest(self):
  result=ir.decode_wav(self.source());data=result['payload'];self.assertEqual(len(data),4154);self.assertEqual(data[12:16],b'fmt ');self.assertEqual(struct.unpack_from('<HHI',data,20),(3,1,48000));self.assertEqual(data[50:54],b'data');self.assertEqual(result['samples'],1024);self.assertTrue(result['truncated']);self.assertEqual(ir.decode_wav(data)['key'],result['key'])
 def test_stereo_wrong_rate_truncation_nan_and_silence_reject(self):
  for bad in [self.source(channels=2),self.source(rate=44100),self.source()[:-3],b'not wav'*10]:
   with self.assertRaises(ValueError):ir.decode_wav(bad)
  good=bytearray(ir.decode_wav(self.source())['payload']);good[58:62]=struct.pack('<f',math.nan)
  with self.assertRaises(ValueError):ir.decode_wav(good)
 def test_checked_import_retains_exact_source_and_consumes_token(self):
  b=self.engine();p=self.preview(b);r=ir.command(b,dict(action='irFileImport',token=p['token'],name='New IR'));self.assertTrue(r['imported']);self.assertIsNone(b.ir_stage);self.assertEqual(len(b.sent),1);self.assertEqual(b.sent[0].folder.key,ir.ROOT)
  out=ir.command(b,dict(action='irFileExport',key=r['key'],name='New IR'));self.assertEqual(base64.b64decode(out['data']),self.source());self.assertEqual(out['source'],'retained-original')
  with self.assertRaises(ValueError):ir.command(b,dict(action='irFileImport',token=p['token'],name='New IR'))
 def test_duplicate_processed_audio_and_name_are_refused_before_send(self):
  for existing in [pa.ProductData(key=ir.decode_wav(self.source())['key'],name='Other'),pa.ProductData(key='Other-key',name='New IR')]:
   b=self.engine();b.items=[existing];p=self.preview(b)
   with self.assertRaises(ValueError):ir.command(b,dict(action='irFileImport',token=p['token'],name='New IR'))
   self.assertFalse(b.sent)
 def test_checksum_order_size_and_expired_identity_reject(self):
  b=self.engine();p=self.preview(b);token=p['token']
  with self.assertRaises(ValueError):ir.command(b,dict(action='irFileChunk',token=token,offset=0,data='AAAA'))
  b.ir_device='b'*64
  with self.assertRaises(ValueError):ir.command(b,dict(action='irFileImport',token=token,name='New IR'))
  self.assertFalse(b.sent)
 def test_unavailable_or_corrupt_source_is_never_fake_export(self):
  b=self.engine();b.items=[pa.ProductData(key='CIR_'+'a'*32,name='Pedal only')]
  with self.assertRaisesRegex(ValueError,'does not expose WAV'):ir.command(b,dict(action='irFileExport',key=b.items[0].key,name='Pedal only'))
 def test_corrupt_archive_and_bad_staged_checksum_are_rejected(self):
  b=self.engine();p=self.preview(b);r=ir.command(b,dict(action='irFileImport',token=p['token'],name='New IR'));path=ir.source_path(b,r['key']);d=json.loads(path.read_text());d['sha256']='0'*64;path.write_text(json.dumps(d))
  with self.assertRaisesRegex(ValueError,'does not expose WAV'):ir.command(b,dict(action='irFileExport',key=r['key'],name='New IR'))
  token=ir.command(b,dict(action='irFileBegin',bytes=len(self.source()),sha256='0'*64))['token'];enc=base64.b64encode(self.source()).decode();ir.command(b,dict(action='irFileChunk',token=token,offset=0,data=enc))
  with self.assertRaisesRegex(ValueError,'checksum'):ir.command(b,dict(action='irFilePreview',token=token))
 def test_library_preservation_failure_stops_without_retry(self):
  b=self.engine();p=self.preview(b);original=b.q._t.send
  def send(m):original(m);b.items.append(pa.ProductData(key='unexpected',name='External change'))
  b.q._t.send=send
  with self.assertRaisesRegex(RuntimeError,'preservation'):ir.command(b,dict(action='irFileImport',token=p['token'],name='New IR'))
  self.assertEqual(len(b.sent),1);self.assertIsNone(b.ir_stage)
if __name__=='__main__':unittest.main()
