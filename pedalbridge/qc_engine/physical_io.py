"""Typed physical I/O controls; preserve independent ports and volatile telemetry."""
import math,json,hashlib,time
from google.protobuf.json_format import MessageToDict
from pyquadcortex.protocol import values
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
from pedalbridge.qc_engine.editor_features import FeatureRejected

INPUTS={1:'Input 1',2:'Input 2',4:'Return 1',5:'Return 2'}
OUTPUTS={1:'Out 1/2',4:'Out 1',5:'Out 2',2:'Out 3/4',6:'Out 3',7:'Out 4',8:'Send 1',9:'Send 2'}
IMPEDANCES=['10 kΩ','33 kΩ','68 kΩ','91 kΩ','130 kΩ','232 kΩ','470 kΩ','1 MΩ','10 MΩ']

def read(q):
 return q._read_state(pa.IOSettingsMessage,lambda m:{p.input_port_id for p in m.settings.in_port}>={1,2,4,5} and {p.output_port_id for p in m.settings.out_port}>={1,2,4,5,6,7,8,9} and m.settings.HasField('hp_port') and m.settings.HasField('usb_port') and m.HasField('xlr1_2_linked') and m.HasField('out3_4_linked'),timeout=5)
def stable(message):
 data=MessageToDict(message,preserving_proto_field_name=True)
 def strip(v):
  if isinstance(v,list):return [strip(x) for x in v]
  if isinstance(v,dict):return {k:strip(x) for k,x in v.items() if k not in ('action','plugged','level_meter','level_meter_l','level_meter_r','limiter_meter','limiter_active_meter')}
  return v
 data=strip(data);data.pop('action',None)
 # Expression position is live telemetry, not a persistent input/output setting.
 for exp in data.get('settings',{}).get('exp_port',[]):exp.pop('level',None)
 return data

def controls(port,kind):
 result=[]
 if port.HasField('level'):
  if not math.isfinite(port.level) or not 0<=port.level<=1:raise RuntimeError('Invalid I/O level returned by the pedal.')
  low,high=(-12,60) if kind=='inputs' else (-40,0) if kind=='usb' else (-40,12)
  result.append(dict(field='level',name='GAIN' if kind=='inputs' else 'LEVEL',value=low+(high-low)*port.level,minimum=low,maximum=high,units='dB',options=[]))
 for field,label,options in [('input_zmode','IMPEDANCE',IMPEDANCES),('input_type','INPUT TYPE',['Instrument','Mic','Mic +48V']),('ground_lift','GROUND LIFT',['Off','On']),('mute','MUTE',['Off','On']),('hp_select','USB TO HEADPHONES',['None','USB 1/2','USB 3/4','Both']),('dry_wet','USB RECORDING',['1/2 Dry · 3/4 Wet','3/4 Dry · 1/2 Wet'])]:
  if field in port.DESCRIPTOR.fields_by_name and port.HasField(field):result.append(dict(field=field,name=label,value=round(float(getattr(port,field))*(len(options)-1)),minimum=0,maximum=len(options)-1,units='',options=options))
 return result

def view(message):
 data=stable(message);s=message.settings;ports=[]
 for kind,items,key,names in [('inputs',s.in_port,'input_port_id',INPUTS),('outputs',s.out_port,'output_port_id',OUTPUTS)]:
  for p in items:
   identifier=getattr(p,key)
   if identifier in names:ports.append(dict(kind=kind,id=identifier,name=names[identifier],plugged=p.plugged if p.HasField('plugged') else None,controls=controls(p,kind)))
 for kind,port,name in [('phones',s.hp_port,'Headphones'),('usb',s.usb_port,'USB')]:ports.append(dict(kind=kind,id=0,name=name,plugged=port.plugged if port.HasField('plugged') else None,controls=controls(port,kind)))
 signature=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return dict(ports=ports,out12Linked=message.xlr1_2_linked,out34Linked=message.out3_4_linked,signature=signature)

def command(engine,b):
 initial=read(engine.q);current=view(initial)
 if b['action']=='physicalIO':return current
 if b.get('ioSignature')!=current['signature']:raise FeatureRejected('I/O settings changed. Refresh before editing.')
 kind=b.get('kind');identifier=b.get('port');field=b.get('field');v=b.get('value');linked=kind=='pairing'
 if linked:
  if field not in ('out12Linked','out34Linked') or type(v) is not bool:raise FeatureRejected('Choose an output pair.')
  encoded=v
 else:
  if type(identifier) is not int:raise FeatureRejected('Choose an I/O port.')
  port=next((p for p in current['ports'] if p['kind']==kind and p['id']==identifier),None)
  control=next((c for c in port['controls'] if c['field']==field),None) if port else None
  if control is None or type(v) not in (float,int) or not math.isfinite(v) or not control['minimum']<=v<=control['maximum']:raise FeatureRejected('Choose a supported I/O control and value.')
  if control['options'] and int(v)!=v:raise FeatureRejected('Choose a valid I/O option.')
  encoded=(v-control['minimum'])/(control['maximum']-control['minimum'])
 if kind=='outputs' and identifier in (1,2) and not current['out12Linked' if identifier==1 else 'out34Linked']:raise FeatureRejected('Pair these outputs or select an individual output.')
 allowed={(kind,identifier,field)}
 families=[({1,4,5},current['out12Linked']),({2,6,7},current['out34Linked'])]
 if kind=='outputs':
  for family,paired in families:
   if identifier in family and paired:allowed|={('outputs',n,field) for n in family}
 if linked:
  family={1,4,5} if field=='out12Linked' else {2,6,7}
  allowed|={('outputs',n,k) for n in family for k in ('level','mute','ground_lift')}
 backup=engine.private/('before-physical-io-'+str(time.time_ns())+'.protobuf');engine.private.mkdir(parents=True,exist_ok=True,mode=0o700);backup.write_bytes(initial.SerializeToString());backup.chmod(0o600)
 if linked:engine.q.set_output_pairing(**{('xlr1_2' if field=='out12Linked' else 'out3_4'):encoded})
 elif kind=='inputs':engine.q.set_input_port(identifier,**{dict(level='level',input_zmode='impedance',input_type='input_type',ground_lift='ground_lift')[field]:values.Encoded(encoded) if field=='level' else encoded})
 elif kind=='outputs':engine.q.set_output_port(identifier,**{field:values.Encoded(encoded) if field=='level' else bool(encoded) if field=='mute' else encoded})
 elif kind=='usb':engine.q.set_usb_port(**{field:values.Encoded(encoded) if field=='level' else encoded})
 elif kind=='phones':
  msg=pa.IOSettingsMessage(action=pa.MessageAction.UPDATE);msg.settings.hp_port.level=encoded;engine.q._t.send(msg)
 deadline=time.monotonic()+4
 while True:
  reply=read(engine.q);result=view(reply)
  if linked:confirmed=result[field]==v
  else:
   item=next(p for p in result['ports'] if p['kind']==kind and p['id']==identifier);actual=next(c['value'] for c in item['controls'] if c['field']==field);confirmed=abs(actual-v)<.001
  unchanged=True
  for old in current['ports']:
   new=next((p for p in result['ports'] if p['kind']==old['kind'] and p['id']==old['id']),None)
   if new is None:unchanged=False;break
   for c in old['controls']:
    if (old['kind'],old['id'],c['field']) in allowed:continue
    found=next((p for p in new['controls'] if p['field']==c['field']),None)
    if found is None or abs(found['value']-c['value'])>.001:unchanged=False;break
  if not linked and (result['out12Linked']!=current['out12Linked'] or result['out34Linked']!=current['out34Linked']):unchanged=False
  if confirmed and unchanged:return result
  if time.monotonic()>=deadline:raise RuntimeError('The pedal did not confirm physical I/O. Nothing was retried; refresh and review the settings.')
  time.sleep(.05)
