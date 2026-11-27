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
    parameters.append(dict(index=index,name=ps.name,wire=raw,real=real,display=display,minimum=0 if options else ps.minimum,maximum=len(options)-1 if options else ps.maximum,units=ps.units,type=ps.type,options=options,dynamic=dynamic,optionIndex=round(raw*(len(options)-1)) if options and isinstance(raw,(float,int)) else None,sceneMode=prm.scene_mode,expression=prm.expression,expressionMinimum=prm.expression_min,expressionMaximum=prm.expression_max,editable=real is not None and isinstance(raw,(float,int)) and len(options)!=1))
   try:bs=protocol.bypass_state(p,targets.Block(row,col,model.hash));bypassed=bs.scenes[scene] if len(bs.scenes)>scene else False
   except (IndexError,AttributeError):bypassed=False
   cells.append(dict(row=row,col=col,id=model.hash,name=title,category=category(spec.category) if spec else 'UTILITY',bypassed=bypassed,parameters=parameters))
  rows.append(dict(row=row,input=chain.in_portid,output=chain.out_portid,cells=cells))
 tempo=None
 try:
  raw=protocol.tempo_params(p).get(0);ps=targets.Tempo().spec_at(0,lambda:catalog)
  if raw is not None and ps:tempo=float(ps.to_real(raw))
 except (AttributeError,ValueError,TypeError,KeyError):pass

 colors=[f'#{c&0xffffff:06x}' for c in p.scene_colors]
 return dict(connected=True,transport='bridge',tempo=tempo,name=name or p.name or 'Current preset',slot=protocol.position_to_slot(position),position=position,folder=folder,scene=scene,sceneNames=[s.strip() or 'Scene '+chr(65+i) for i,s in enumerate(p.scene_labels)],sceneColors=colors,rows=rows,stomps=[a._asdict() for a in protocol.stomp_assignments(p)])
