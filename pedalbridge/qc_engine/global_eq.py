"""Global EQ scales from installed Cortex Control model definitions.

20..20000 Hz, skew0.3; Q0.1..10; gain-12..12dB; output-20..20dB.
Definitions establish the screen mapping, native sparse readback qualifies writes.
"""
import hashlib,json,math,time
from pyquadcortex.protocol import values
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected

def read(q):
 # A sparse delayed UPDATE may carry only bypass. A setting read must wait for
 # the complete READ response, never mistake that late echo for all28 controls.
 return q._read_state(pa.GlobalEQMessage,lambda m:m.HasField('bypassed') and {p.parameter_index for p in m.parameters}==set(range(28)),timeout=5)

def raw(message):return {p.parameter_index:float(p.value) for p in message.parameters}
def view(message):
 data=raw(message)
 if set(data)!=set(range(28)) or any(not math.isfinite(v) or not 0<=v<=1 for v in data.values()):raise RuntimeError('Global EQ returned incomplete settings.')
 bands=[]
 for n in range(5):
  base=n*5;bands.append(dict(gain=data[base]*24-12,frequency=20+19980*data[base+1]**(1/.3),q=.1+9.9*data[base+2],type=round(data[base+3]*4),enabled=data[base+4]>.5))
 signature=hashlib.sha256(json.dumps([bool(message.bypassed),sorted(data.items())],separators=(',',':')).encode()).hexdigest()
 return dict(bands=bands,output=data[25]*40-20,out12=data[26]>.5,out34=data[27]>.5,bypassed=bool(message.bypassed),signature=signature)

def command(engine,b):
 initial=read(engine.q);current=view(initial)
 if b['action']=='globalEQ':return current
 if b.get('eqSignature')!=current['signature']:raise FeatureRejected('Global EQ changed. Refresh its settings before editing.')
 action=b['action'];expected=raw(initial);bypassed=initial.bypassed
 if action=='globalEQBypass':
  bypassed=b.get('bypassed')
  if type(bypassed) is not bool:raise FeatureRejected('Choose Global EQ on or off.')
  index=None
 else:
  key=b.get('field');v=b.get('value');band=b.get('band')
  if key in ('gain','frequency','q','type','enabled'):
   if type(band) is not int or not 0<=band<5:raise FeatureRejected('Choose EQ band 1–5.')
   offset={'gain':0,'frequency':1,'q':2,'type':3,'enabled':4}[key];index=band*5+offset
  elif key in ('output','out12','out34'):index={'output':25,'out12':26,'out34':27}[key]
  else:raise FeatureRejected('Choose a valid EQ control.')
  if key in ('enabled','out12','out34'):
   if type(v) is not bool:raise FeatureRejected('Choose on or off.')
   encoded=float(v)
  else:
   limits={'gain':(-12,12),'frequency':(20,20000),'q':(.1,10),'type':(0,4),'output':(-20,20)};low,high=limits[key]
   if type(v) not in (int,float) or not math.isfinite(v) or not low<=v<=high or key=='type' and int(v)!=v:raise FeatureRejected('EQ value is outside its range.')
   encoded=((v-low)/(high-low))**(.3 if key=='frequency' else 1)
  expected[index]=encoded
 # Preserve a private native global snapshot before the one sparse write.
 engine.private.mkdir(parents=True,exist_ok=True,mode=0o700)
 backup=engine.private/('before-global-eq-'+str(time.time_ns())+'.protobuf');backup.write_bytes(initial.SerializeToString());backup.chmod(0o600)
 if index is None:engine.q.set_global_eq_bypassed(bypassed)
 else:engine.q.set_global_eq_band(index,values.Encoded(encoded))
 deadline=time.monotonic()+3
 while True:
  reply=read(engine.q);actual=raw(reply)
  if bool(reply.bypassed)==bypassed and set(actual)==set(expected) and all(abs(actual[i]-v)<.00005 for i,v in expected.items()):return view(reply)
  if time.monotonic()>=deadline:raise RuntimeError('The pedal did not confirm Global EQ. Refresh before editing; nothing was retried.')
  time.sleep(.04)
