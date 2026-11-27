"""Typed local performance and clipboard operations; no cloud or raw client payloads."""
import hashlib,json,math,secrets
from pyquadcortex import protocol
from pyquadcortex.protocol import targets,values
from pyquadcortex.protocol.proto import Preset_pb2 as bp
from pedalbridge.qc_engine.editor_features import FeatureRejected,wait

ACTIONS={'blockScene','copyBlock','pasteBlock','clipboard','stompConfig','unassign','expressionBypass','performanceInfo','tempoParameter','tempoBeat'}
def clip_view(engine):
 c=getattr(engine,'clipboard',None)
 return {k:c[k] for k in ('token','name','model')} if c else None

def decorate(engine):
 p=engine.preset
 return dict(clipboard=clip_view(engine),stompNames=dict(p.stomp_labels),singleStompNames=dict(p.single_stomp_labels),stompMomentary=dict(p.stomp_is_momentary))

def block(engine,b):
 cell=engine.cell(b);model=engine.model_at(engine.preset,cell.row,cell.column)
 if not model or not model.hash:raise FeatureRejected('Select a device block.')
 if (b.get('context') or {}).get('model')!=model.hash:raise FeatureRejected('The selected block changed. Refresh before editing.')
 return cell,model

def send_model(engine,row,col,source,bypass):
 p=bp.BinaryPreset();model=p.chains.add(row=row).models.add();model.CopyFrom(source);model.column=col
 cb=p.bypass.add(row=row).colBypass.add();cb.CopyFrom(bypass);cb.column=col
 engine.q.write_preset(p)

def command(engine,b):
 action=b['action']
 if action=='clipboard':return clip_view(engine) or {}
 if action=='performanceInfo':
  from pedalbridge.qc_engine.model import control_parameters
  tempo=engine.preset.tempoProgramData
  from pyquadcortex.protocol import enums
  parameters=control_parameters(engine.q,engine.preset,targets.Tempo(),tempo[0],engine.scene) if tempo else []
  named={2:['Off','On'],4:['Muted','Audible'],6:[v.name.replace('_',' ').title() for v in enums.TimeSignature],7:['1/4','1/8','1/8 triplet','1/16'],8:['Blip','Block','Cowbell','Digital','Drum Kit','Soft Kit'],9:['Multi','Headphones','Out 1/2','Out 3/4','Send 1/2']}
  raw=protocol.tempo_params(engine.preset)
  for index,options in named.items():
   if index not in raw:continue
   spec=targets.Tempo().spec_at(index,lambda:engine.q.catalog)
   item=dict(index=index,name={4:'PLAYBACK',6:'TIME SIGNATURE',7:'SUBDIVISION'}.get(index,spec.name),real=round(raw[index]*(len(options)-1)),wire=raw[index],minimum=0,maximum=len(options)-1,units='',options=options,editable=True)
   parameters=[p for p in parameters if p['index']!=index]+[item]
  return dict(parameters=sorted([p for p in parameters if p['index']!=1],key=lambda p:p['index']),beats={str(k):int(v) for k,v in protocol.beats(engine.preset).items()},stompNames=dict(engine.preset.stomp_labels),singleStompNames=dict(engine.preset.single_stomp_labels),momentary=dict(engine.preset.stomp_is_momentary))

 if action in ('blockScene','copyBlock','unassign','expressionBypass'):
  cell,model=block(engine,b)
 if action=='copyBlock':
  original=bp.Model();original.CopyFrom(model);cb=bp.ColBypass();cb.CopyFrom(engine.preset.bypass[cell.row].colBypass[cell.column])
  visible=next(v for r in engine.snapshot['rows'] for v in r['cells'] if (v['row'],v['col'])==(cell.row,cell.column))
  engine.clipboard=dict(token=secrets.token_hex(16),name=visible['name'],model=model.hash,category=visible['category'],data=original,bypass=cb)
  engine.snapshot.update(decorate(engine));return clip_view(engine)
 if action=='blockScene':
  enabled=b.get('enabled')
  if type(enabled) is not bool:raise FeatureRejected('Choose whether bypass follows scenes.')
  if enabled and any(v.expression for v in model.bypass_expression):raise FeatureRejected('Remove expression bypass before assigning bypass to Scenes.')
  cb=bp.ColBypass();cb.CopyFrom(engine.preset.bypass[cell.row].colBypass[cell.column]);cb.sceneMode=enabled
  active=protocol.bypass_state(engine.preset,cell).scenes[engine.scene]
  if not enabled:
   for item in cb.sceneBypass:item.bypass=active
  before=engine.model_signatures(engine.preset);send_model(engine,cell.row,cell.column,model,cb)
  def confirmed():
   bs=protocol.bypass_state(engine.preset,cell)
   return bs.scene_mode==enabled and (enabled or all(v==active for v in bs.scenes)) and engine.model_signatures(engine.preset)==before
  wait(engine,confirmed,'The pedal did not confirm the block scene assignment.')
 elif action=='pasteBlock':
  c=getattr(engine,'clipboard',None)
  if not c or b.get('token')!=c['token']:raise FeatureRejected('Copy the block again on this connection before pasting.')
  cell=engine.cell(b);old=engine.model_at(engine.preset,cell.row,cell.column)
  if old and old.hash:raise FeatureRejected('Choose an empty grid position for Paste. Existing effects are preserved.')
  if not any(m['id']==c['model'] for m in engine.catalog):raise FeatureRejected('The copied model is unavailable on this pedal.')
  if c.get('category')=='NEURAL CAPTURE':raise FeatureRejected('Capture clipboard save behavior is not yet qualified; use the Capture browser for now.')
  before=engine.model_signatures(engine.preset);expected=before.copy();signature=engine.model_signature(c['data']);expected[signature]+=1
  send_model(engine,cell.row,cell.column,c['data'],c['bypass'])
  def confirmed():
   target=engine.model_at(engine.preset,cell.row,cell.column)
   bs=protocol.bypass_state(engine.preset,cell)
   return target is not None and engine.model_signature(target)==signature and engine.model_signatures(engine.preset)==expected and bs.scene_mode==c['bypass'].sceneMode and bs.scenes==tuple(v.bypass for v in c['bypass'].sceneBypass)
  wait(engine,confirmed,'Clipboard paste was not fully confirmed.')
 elif action=='unassign':
  engine.q.clear_stomp_assignment(cell)
  wait(engine,lambda:not any((s.row,s.column)==(cell.row,cell.column) for s in protocol.stomp_assignments(engine.preset)),'Footswitch removal was not confirmed.')
 elif action=='stompConfig':
  switch=b.get('switch');field=b.get('field');v=b.get('value')
  if type(switch) is not int or not 0<=switch<8:raise FeatureRejected('Choose footswitch A–H.')
  assignments=[s for s in protocol.stomp_assignments(engine.preset) if s.footswitch==switch]
  if not assignments:raise FeatureRejected('Assign a block to this footswitch first.')
  if field=='name':
   if not isinstance(v,str) or len(v)>24:raise FeatureRejected('Footswitch names are limited to 24 characters.')
   v=v.strip();single=len(assignments)==1;engine.q.set_stomp_label(switch,v,single=single)
   wait(engine,lambda:(engine.preset.single_stomp_labels if single else engine.preset.stomp_labels).get(switch,'')==v,'Footswitch name was not confirmed.')
  elif field=='momentary':
   if type(v) is not bool or len(assignments)!=1:raise FeatureRejected('Momentary requires exactly one assigned block.')
   engine.q.set_stomp_momentary(switch,v)
   wait(engine,lambda:engine.preset.stomp_is_momentary.get(switch,False)==v,'Footswitch behavior was not confirmed.')
  else:raise FeatureRejected('Choose a valid footswitch setting.')
 elif action=='expressionBypass':
  pedal=b.get('pedal');mode=b.get('mode',0);delay=b.get('delay',0)
  if type(pedal) is not int or pedal not in (0,1,2) or type(mode) is not int or mode not in (0,1,2) or type(delay) is not int or not 0<=delay<=5000 or any(type(b.get(k,False)) is not bool for k in ('invert','latch')):raise FeatureRejected('Choose valid expression bypass settings.')
  if pedal and protocol.bypass_state(engine.preset,cell).scene_mode:raise FeatureRejected('Turn off Bypass follows scenes before assigning expression bypass.')
  engine.q.set_expression_bypass(cell,pedal,mode,b.get('invert',False),values.Milliseconds(delay),b.get('latch',False))
  def confirmed():
   m=engine.model_at(engine.preset,cell.row,cell.column)
   if not pedal:return not any(v.expression for v in m.bypass_expression)
   return bool(m.bypass_expression) and m.bypass_expression[0].expression==pedal and bool(m.expression_bypass_info) and m.expression_bypass_info[0].type==mode and m.expression_bypass_info[0].delay_ms==delay and m.expression_bypass_info[0].invert==b.get('invert',False) and m.expression_bypass_info[0].latch_emulation==b.get('latch',False)
  wait(engine,confirmed,'Expression bypass was not confirmed.')
 elif action=='tempoBeat':
  beat=b.get('beat');state=b.get('value')
  if type(beat) is not int or not 1<=beat<=13 or type(state) is not int or not 0<=state<=3:raise FeatureRejected('Choose beat1–13 and a valid accent.')
  engine.q.set_beat(beat,state)
  wait(engine,lambda:int(protocol.beats(engine.preset).get(beat,-1))==state,'Metronome beat was not confirmed.')
 elif action=='tempoParameter':
  index=b.get('index');value=b.get('value')
  info=command(engine,dict(action='performanceInfo'));p=next((p for p in info['parameters'] if p['index']==index),None)
  if type(index) is not int or index==1 or p is None or type(value) not in (int,float) or not math.isfinite(value) or not p['minimum']<=value<=p['maximum'] or p['options'] and int(value)!=value:raise FeatureRejected('Choose a valid preset metronome control.')
  target=targets.Tempo();spec=target.spec_at(index,lambda:engine.q.catalog);encoded=value/(len(p['options'])-1) if p['options'] else spec.to_normalized(value)
  engine.q.set_param(target,index,values.Encoded(encoded))
  wait(engine,lambda:abs(protocol.tempo_params(engine.preset).get(index,-1)-encoded)<.00005,'Preset tempo/metronome setting was not confirmed.')
 else:raise FeatureRejected('Unsupported performance operation.')
 engine.snapshot.update(decorate(engine));return engine.snapshot
