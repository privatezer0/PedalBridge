"""Row-addressed controls with exact target context and model preservation."""
import math
from pyquadcortex import protocol
from pyquadcortex.protocol import targets,values
from pedalbridge.qc_engine.editor_features import FeatureRejected,wait

TARGETS={'gate':targets.LaneInput,'output':targets.LaneOutput,'splitter':targets.Splitter,'mixer':targets.Mixer}
def row(engine,b):
 index=b.get('row')
 if type(index) is not int or not 0<=index<4:raise FeatureRejected('Choose a valid signal row.')
 return index,next((c for i,c in enumerate(engine.preset.chains) if (c.row if c.HasField('row') else i)==index),None)
def context(engine,b):
 index,chain=row(engine,b);view=next((r for r in engine.snapshot['rows'] if r['row']==index),None)
 if chain is None or view is None:raise FeatureRejected('The signal row is unavailable.')
 expected=b.get('context') or {}
 if b['action']=='routing':
  if expected.get('rowInput')!=view.get('input') or expected.get('rowOutput')!=view.get('output'):raise FeatureRejected('The row routing changed. Refresh before editing.')
 elif b['action']=='split':
  if index%2:raise FeatureRejected('Only rows 1 and 3 can branch.')
  if expected.get('branch')!=view.get('branch'):raise FeatureRejected('The branch changed. Refresh before editing.')
 else:
  kind=b.get('control');control=view.get('controls',{}).get(kind)
  if kind not in TARGETS or not control or expected.get('controlSignature')!=control.get('signature'):raise FeatureRejected('The row control changed. Refresh before editing.')
 return index,chain,view

def command(engine,b):
 index,chain,view=context(engine,b);before=engine.model_signatures(engine.preset);stomps=sorted((s.row,s.column,s.footswitch) for s in protocol.stomp_assignments(engine.preset))
 def preserved():return before==engine.model_signatures(engine.preset) and stomps==sorted((s.row,s.column,s.footswitch) for s in protocol.stomp_assignments(engine.preset))
 if b['action']=='routing':
  from pyquadcortex.protocol.enums import Input,Output
  keys=[k for k in ('input','output') if k in b]
  if len(keys)!=1 or type(b[keys[0]]) is not int:raise FeatureRejected('Choose one input or output destination.')
  key=keys[0]
  try:port=(Input if key=='input' else Output)(b[key])
  except ValueError:raise FeatureRejected('Choose a supported routing destination.') from None
  getattr(engine.q,'set_chain_'+key)(index,port)
  wait(engine,lambda:next(r for r in engine.snapshot['rows'] if r['row']==index)[key]==int(port) and preserved(),'The routing destination was not confirmed.')
 elif b['action']=='split':
  split=b.get('split');mix=b.get('mix')
  if type(split) is not int or type(mix) is not int or not (-1<=split<8 and -1<=mix<8) or split==-1 and mix!=-1 or mix!=-1 and mix<split:raise FeatureRejected('Choose valid split and merge positions.')
  lower=next((r for r in engine.snapshot['rows'] if r['row']==index+1),{})
  if split>=0 and view['branch']['split']<0 and (lower.get('cells') or lower.get('input',0)!=0):raise FeatureRejected('The lower row is in use. Clear its independent input and move its blocks before creating a branch.')
  engine.q.set_split(index,split,mix)
  wait(engine,lambda:next(r for r in engine.snapshot['rows'] if r['row']==index).get('branch')==dict(split=split,mix=mix) and preserved(),'The branch change was not confirmed.')
 else:
  kind=b['control'];target=TARGETS[kind](index);prm=b.get('index');value=b.get('value')
  if type(prm) is not int or type(value) not in (int,float) or not math.isfinite(value):raise FeatureRejected('Choose a valid row control value.')
  item=next((p for p in view['controls'][kind]['parameters'] if p['index']==prm and p['editable']),None)
  if item is None:raise FeatureRejected('This row parameter is read-only.')
  options=item['options'];spec=target.spec_at(prm,lambda:engine.q.catalog)
  if options:
   if int(value)!=value or not 0<=value<len(options):raise FeatureRejected('Choose a valid row control option.')
   encoded=value/(len(options)-1)
  else:
   if not item['minimum']<=value<=item['maximum']:raise FeatureRejected('Row control value is outside its range.')
   encoded=spec.to_normalized(value)
  engine.q.set_param(target,prm,values.Encoded(encoded))
  def confirmed():
   r=next(r for r in engine.snapshot['rows'] if r['row']==index);p=next(p for p in r['controls'][kind]['parameters'] if p['index']==prm)
   return abs(p['wire']-encoded)<.00005 and preserved()
  wait(engine,confirmed,'The row parameter was not confirmed.')
 return engine.snapshot
