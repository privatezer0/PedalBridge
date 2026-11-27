"""Sanitized view model. Never sends owner identifiers or native preset payloads to UI."""
import math,re
from pyquadcortex import protocol
from pyquadcortex.protocol import targets

def category(name):
 for key,group in [('capture','NEURAL CAPTURE'),('amplifier','AMP'),('cabsim','CAB'),('overdrive','OVERDRIVE'),('delay','DELAY'),('reverb','REVERB'),('compressor','COMPRESSOR'),('pitch','PITCH'),('modulation','MODULATION'),('equalizer','EQ'),('looper','LOOPER'),('fx loop','FX LOOP'),('wah','WAH/FILTER'),('filter','WAH/FILTER'),('synth','SYNTH')]:
  if key in name.lower():return group
 return 'UTILITY'

def catalog_view(catalog):
 return [dict(id=m.id,name=m.name,category=category(m.category),family=m.category,basedOn=m.based_on) for m in catalog if not m.hidden and not m.internal and not m.category_hidden]


def control_parameters(q,p,target,model,scene):
 parameters=[];spec=target.wire_model(lambda:q.catalog)
 for ix,prm in enumerate(model.params):
  index=prm.index if prm.HasField('index') else ix;ps=next((v for v in spec.parameters if v.index==index),None)
  if not ps or ps.hidden or ps.type in ('empty','meter','grMeter','string') or not prm.param_values:continue
  v=prm.param_values[min(scene if prm.scene_mode else 0,len(prm.param_values)-1)]
  if v.WhichOneof('value')!='float_value' or not math.isfinite(v.float_value):continue
  raw=v.float_value;options=list(prm.dynamic_steps) or list(ps.options) or (["Off","On"] if ps.type in ("switch","toggleButton") else [])
  try:real=round(raw*(len(options)-1)) if options else float(ps.to_real(raw))
  except (ValueError,TypeError,AttributeError):continue
  parameters.append(dict(index=index,name=ps.name,wire=raw,real=real,display=options[max(0,min(len(options)-1,round(real)))] if options else f'{real:.2f}'.rstrip('0').rstrip('.')+(' '+ps.units if ps.units else ''),minimum=0 if options else ps.minimum,maximum=len(options)-1 if options else ps.maximum,units=ps.units,options=options,editable=len(options)!=1 and not (isinstance(target,targets.LaneOutput) and index in (2,3)),readOnlyReason='Mute/Solo readback is not qualified on this firmware.' if isinstance(target,targets.LaneOutput) and index in (2,3) else '',sceneMode=prm.scene_mode,expression=prm.expression))
 return parameters

def row_controls(q,p,chain,row,scene):
 import hashlib
 result={}
 for key,cls in [('gate',targets.LaneInput),('output',targets.LaneOutput),('splitter',targets.Splitter),('mixer',targets.Mixer)]:
  if key in ('splitter','mixer') and row%2:continue
  target=cls(row);items=getattr(chain,target.collection)
  if not items:continue
  model=items[0]
  result[key]=dict(parameters=control_parameters(q,p,target,model,scene),signature=hashlib.sha256(model.SerializeToString(deterministic=True)).hexdigest())
 points=list(chain.split_control_points)
 return result,dict(split=points[0].split,mix=points[0].mix) if points and row%2==0 else dict(split=-1,mix=-1)

def normalize(q,p,scene=0,name='',position=0,folder=''):
 catalog=q.catalog;scene=max(0,min(7,int(scene)));rows=[]
 for ri,chain in enumerate(p.chains):
  row=chain.row if chain.HasField('row') else ri;cells=[]
  for ci,model in enumerate(chain.models):
   if not model.hash:continue
   col=model.column if model.HasField('column') else ci;spec=catalog.get(model.hash);title=spec.name if spec else 'Unknown model';parameters=[];wire_spec=targets.Block(row,col,model.hash).wire_model(lambda:catalog) if spec else None
   for ix,prm in enumerate(model.params):
    index=prm.index if prm.HasField('index') else ix
    ps=next((v for v in wire_spec.parameters if v.index==index),None) if wire_spec else None
    if not ps:continue
    vs=prm.param_values
    if not vs:continue
    value=vs[min(scene if prm.scene_mode else 0,len(vs)-1)]
    field=value.WhichOneof('value');raw=getattr(value,field) if field else None
    if ps.type=='string':
     if ps.name=='file_name' and isinstance(raw,str):title=raw[64:] if re.match('^[0-9a-fA-F]{64}',raw) else raw
     continue
    if ps.hidden:continue
    if ps.type in ['empty','meter','grMeter']:continue
    real=None;options=protocol.param_options(p,targets.Block(row,col,model.hash),index) or list(ps.options);dynamic=bool(prm.dynamic_steps)
    if isinstance(raw,(float,int)) and math.isfinite(raw):
     try:real=float(ps.to_real(raw))
     except (ValueError,TypeError,AttributeError):pass
    if options and isinstance(raw,(float,int)):real=round(raw*(len(options)-1))
    display=(f'{real:.2f}'.rstrip('0').rstrip('.') if real is not None else '—')+(' '+ps.units if ps.units else '')
    if options and isinstance(raw,(float,int)):display=options[max(0,min(len(options)-1,round(raw*(len(options)-1))))]
    parameters.append(dict(index=index,name=ps.name,wire=raw,real=real,display=display,minimum=0 if options else ps.minimum,maximum=len(options)-1 if options else ps.maximum,units=ps.units,type=ps.type,options=options,dynamic=dynamic,optionIndex=round(raw*(len(options)-1)) if options and isinstance(raw,(float,int)) else None,sceneMode=prm.scene_mode,expression=prm.expression,expressionMinimum=prm.expression_min,expressionMaximum=prm.expression_max,editable=model.hash!=27002 and real is not None and isinstance(raw,(float,int)) and len(options)!=1))
   try:bs=protocol.bypass_state(p,targets.Block(row,col,model.hash));bypassed=bs.scenes[scene] if len(bs.scenes)>scene else False
   except (IndexError,AttributeError):bypassed=False;bs=None
   cells.append(dict(row=row,col=col,id=model.hash,name=title,category=category(spec.category) if spec else 'UTILITY',bypassed=bypassed,bypassFollowsScenes=bool(bs and bs.scene_mode),expressionBypass=dict(pedal=model.bypass_expression[0].expression if model.bypass_expression else 0,mode=model.expression_bypass_info[0].type if model.expression_bypass_info else 0,delay=model.expression_bypass_info[0].delay_ms if model.expression_bypass_info else 0,invert=model.expression_bypass_info[0].invert if model.expression_bypass_info else False,latch=model.expression_bypass_info[0].latch_emulation if model.expression_bypass_info else False),parameters=parameters))
  controls,branch=row_controls(q,p,chain,row,scene)
  rows.append(dict(row=row,input=chain.in_portid,output=chain.out_portid,cells=cells,controls=controls,branch=branch))
 tempo=None
 try:
  raw=protocol.tempo_params(p).get(0);ps=targets.Tempo().spec_at(0,lambda:catalog)
  if raw is not None and ps:tempo=float(ps.to_real(raw))
 except (AttributeError,ValueError,TypeError,KeyError):pass

 colors=[f'#{c&0xffffff:06x}' for c in p.scene_colors]
 return dict(connected=True,transport='bridge',tempo=tempo,name=name or p.name or 'Current preset',slot=protocol.position_to_slot(position),position=position,folder=folder,scene=scene,sceneNames=[s.strip() or 'Scene '+chr(65+i) for i,s in enumerate(p.scene_labels)],sceneColors=colors,rows=rows,stomps=[a._asdict() for a in protocol.stomp_assignments(p)])
