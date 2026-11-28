"""Bounded WAV import and export of retained original sources, never fake pedal extraction."""
import base64,datetime,hashlib,json,math,re,secrets,struct,time
from pathlib import Path
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected,fingerprint
ACTIONS={'irFileBegin','irFileChunk','irFilePreview','irFileCancel','irFileImport','irFileExport'}
MAX_FILE=512*1024
ROOT='local_ir_root'

def digest(data):return hashlib.sha256(data).hexdigest()
def decode_wav(data):
 if not 44<=len(data)<=MAX_FILE or data[:4]!=b'RIFF' or data[8:12]!=b'WAVE':raise FeatureRejected('Choose a mono 48 kHz WAV file smaller than 512 KB.')
 # Some JUCE files overstate RIFF length; all actual chunks must still be bounded.
 offset=12;fmt=None;audio=None
 while offset+8<=len(data):
  tag,size=struct.unpack_from('<4sI',data,offset);offset+=8
  if size>len(data)-offset:raise FeatureRejected('WAV contains a truncated chunk.')
  chunk=data[offset:offset+size];offset+=size+(size%2)
  if tag==b'fmt ':
   if fmt is not None or len(chunk)<16:raise FeatureRejected('Invalid WAV format chunk.')
   fmt=struct.unpack_from('<HHIIHH',chunk)
  elif tag==b'data':
   if audio is not None:raise FeatureRejected('WAV must contain one audio data chunk.')
   audio=chunk
 if fmt is None or audio is None:raise FeatureRejected('WAV audio or format chunk is missing.')
 encoding,channels,rate,byte_rate,align,bits=fmt
 if channels!=1 or rate!=48000:raise FeatureRejected('This version imports mono 48 kHz WAV files. Convert other rates or stereo files first.')
 if not (encoding==1 and bits in (8,16,24,32) or encoding==3 and bits==32) or align!=bits//8 or byte_rate!=rate*align or len(audio)%align:raise FeatureRejected('Use PCM 8/16/24/32-bit or IEEE float32 WAV audio.')
 frames=len(audio)//align
 if not frames:raise FeatureRejected('WAV contains no samples.')
 samples=[]
 for i in range(frames):
  raw=audio[i*align:(i+1)*align]
  value=struct.unpack('<f',raw)[0] if encoding==3 else (raw[0]-128)/128 if bits==8 else int.from_bytes(raw,'little',signed=True)/(2**(bits-1))
  if not math.isfinite(value) or abs(value)>1:raise FeatureRejected('WAV samples must be finite and within −1 to +1.')
  if i<1024:samples.append(value)
 if not any(samples):raise FeatureRejected('The first 1,024 WAV samples are silent.')
 samples.extend([0.]*(1024-len(samples)));raw=struct.pack('<1024f',*samples)
 # Measured Cortex Control4.1.0 wire format: fmt18/float32, fact1024, data4096.
 # Keep its RIFF size value too; actual payload is4154 bytes (JUCE overstates it).
 payload=b'RIFF'+struct.pack('<I',4192)+b'WAVEfmt '+struct.pack('<IHHIIHHH',18,3,1,48000,192000,4,32,0)+b'fact'+struct.pack('<II',4,1024)+b'data'+struct.pack('<I',4096)+raw
 # Native key is MD5 of sample bytes, with each byte hex formatted without padding.
 key='CIR_'+''.join(format(v,'x') for v in hashlib.md5(raw).digest())
 return dict(payload=payload,key=key,frames=frames,samples=1024,truncated=frames>1024,padded=frames<1024)

def identity(engine):
 value=getattr(engine,'ir_device',None)
 if not value:
  serial=engine.q.version().device_serial_number
  if not serial:raise FeatureRejected('The pedal identity is unavailable.')
  value=digest(serial.encode());engine.ir_device=value
 return value

def source_path(engine,key):
 if not isinstance(key,str) or not re.fullmatch(r'CIR_[0-9a-f]{16,32}',key):raise FeatureRejected('Choose a native imported IR.')
 return Path(engine.private)/'IR Sources'/identity(engine)/(digest(key.encode())+'.json')

def archive(engine,key,name,source,info):
 p=source_path(engine,key);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 doc=dict(version=1,key=key,name=name,source=base64.b64encode(source).decode(),sha256=digest(source),processedSHA256=digest(info['payload']))
 temp=p.with_suffix('.pending');temp.write_text(json.dumps(doc));temp.chmod(0o600);temp.replace(p)

def original(engine,entry):
 if not re.fullmatch(r'CIR_[0-9a-f]{16,32}',entry.key):return None
 try:
  p=source_path(engine,entry.key)
  if p.stat().st_size>MAX_FILE*2:return None
  d=json.loads(p.read_text());raw=base64.b64decode(d['source'],validate=True);info=decode_wav(raw)
  if d['key']==entry.key and d['name']==entry.name and digest(raw)==d['sha256'] and info['key']==entry.key and digest(info['payload'])==d['processedSHA256']:return raw
 except (OSError,ValueError,KeyError,TypeError):pass
 return None

def stage(engine,b):
 s=getattr(engine,'ir_stage',None)
 if not s or s['token']!=b.get('token') or time.monotonic()-s['time']>300 or s['identity']!=identity(engine):raise FeatureRejected('Choose the IR file again; the preview expired.')
 return s

def command(engine,b):
 action=b['action']
 if action=='irFileBegin':
  size=b.get('bytes');sha=b.get('sha256')
  if type(size) is not int or not 44<=size<=MAX_FILE or not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{64}',sha):raise FeatureRejected('Choose a WAV smaller than 512 KB.')
  engine.ir_stage=dict(token=secrets.token_hex(16),time=time.monotonic(),identity=identity(engine),size=size,sha=sha,encoded='');return dict(token=engine.ir_stage['token'])
 if action=='irFileCancel':
  if getattr(engine,'ir_stage',None) and engine.ir_stage['token']==b.get('token'):engine.ir_stage=None
  return dict(cancelled=True)
 if action=='irFileExport':
  e=next((e for e in engine.q.list_irs(timeout=6) if e.key==b.get('key') and e.name==b.get('name')),None)
  raw=original(engine,e) if e else None
  if raw is None:raise FeatureRejected('The pedal does not expose WAV downloads. Original WAV export is available only for files imported by QCPad on this helper.')
  name=re.sub(r'[\\/:\x00-\x1f]','_',e.name)[:60] or 'Impulse'
  return dict(filename=name+'.wav',data=base64.b64encode(raw).decode(),bytes=len(raw),sha256=digest(raw),source='retained-original')
 s=stage(engine,b)
 if action=='irFileChunk':
  data=b.get('data');offset=b.get('offset')
  if type(offset) is not int or offset!=len(s['encoded']) or not isinstance(data,str) or not 0<len(data)<=12288 or len(s['encoded'])+len(data)>((s['size']+2)//3)*4 or not re.fullmatch(r'[A-Za-z0-9+/]*={0,2}',data):raise FeatureRejected('IR chunks are out of order or too large.')
  s['encoded']+=data;return dict(received=len(s['encoded']))
 if action=='irFilePreview':
  try:raw=base64.b64decode(s['encoded'],validate=True)
  except ValueError:raise FeatureRejected('IR file encoding is invalid.')
  if len(raw)!=s['size'] or digest(raw)!=s['sha']:raise FeatureRejected('IR file checksum does not match.')
  info=decode_wav(raw);s.update(raw=raw,info=info)
  return dict(token=s['token'],frames=info['frames'],samples=1024,truncated=info['truncated'],padded=info['padded'],sampleRate=48000)
 if action!='irFileImport' or 'info' not in s:raise FeatureRejected('Preview the WAV first.')
 name=b.get('name')
 if not isinstance(name,str) or not 1<=len(name.strip())<=60 or any(ord(c)<32 or c in '/\\:' for c in name):raise FeatureRejected('Choose an IR name of 1–60 characters without slashes.')
 name=name.strip();before=engine.q.list_irs(timeout=6);info=s['info']
 if len(before)>=2048:raise FeatureRejected('The pedal IR library is full.')
 if any(e.key==info['key'] for e in before):raise FeatureRejected('This processed IR already exists on the pedal. Nothing was overwritten.')
 if any(e.name.casefold()==name.casefold() for e in before):raise FeatureRejected('An IR with this name already exists. Choose another name.')
 preserved={e.key:e.SerializeToString(deterministic=True) for e in before};tone=fingerprint(engine)
 # Retain the original before the one write, even if the confirmation is lost.
 archive(engine,info['key'],name,s['raw'],info)
 rid=engine.q._t.next_request_id();message=pa.FileMessage(action=pa.MessageAction.CREATE,type=1,request_id=rid,ir_payload=info['payload']);message.folder.key=ROOT;message.folder.is_factory=False;message.folder.files.add(name=name,date=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
 engine.ir_stage=None
 try:engine.q._t.await_broadcast(pa.FileMessage,lambda:engine.q._t.send(message),timeout=8,match=lambda r:r.HasField('request_id') and r.request_id==rid and r.folder.key==ROOT)
 except TimeoutError:pass # Read-only reconciliation; never resend a possibly accepted CREATE.
 deadline=time.monotonic()+6
 while True:
  after=engine.q.list_irs(timeout=6);found=next((e for e in after if e.key==info['key'] and e.name==name),None)
  others={e.key:e.SerializeToString(deterministic=True) for e in after if e.key!=info['key']}
  if found and others==preserved:break
  if others!=preserved:raise RuntimeError('IR library preservation did not confirm. Stop and refresh; nothing was retried.')
  if time.monotonic()>=deadline:raise RuntimeError('IR import was not confirmed. Refresh the library before trying another import; nothing was retried.')
  time.sleep(.15)
 engine.refresh()
 if fingerprint(engine)!=tone:raise RuntimeError('The live preset changed during import. Refresh before editing.')
 return dict(imported=True,key=found.key,name=found.name,originalRetained=True)
