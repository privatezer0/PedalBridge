"""Native IR library references; no filesystem paths or arbitrary raw payloads."""
from pyquadcortex.protocol.proto import Preset_pb2 as bp
from pedalbridge.qc_engine.advanced_features import block,send_model
from pedalbridge.qc_engine.editor_features import FeatureRejected,wait
ACTIONS={'irLibrary','irAssign'}
LOADERS=set(range(29001,29009))
def library(engine):return engine.q.list_irs(timeout=6)
def command(engine,b):
 if b['action']=='irLibrary':
  from pedalbridge.qc_engine.ir_files import original
  return dict(entries=[dict(key=e.key,name=e.name,exportAvailable=original(engine,e) is not None) for e in library(engine) if e.key and e.name])
 cell,old=block(engine,b)
 if old.hash not in LOADERS:raise FeatureRejected('Select an IR Loader block first.')
 slot=b.get('slot')
 if type(slot) is not int or slot not in (0,1):raise FeatureRejected('Choose IR slot 1 or 2.')
 entry=next((e for e in library(engine) if e.key==b.get('key') and e.name==b.get('name')),None)
 if entry is None:raise FeatureRejected('This IR is no longer in the pedal library. Refresh before assigning.')
 model=bp.Model();model.CopyFrom(old)
 for index,value in ((2 if slot==0 else 10,entry.key),(22 if slot==0 else 23,entry.name)):
  param=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==index),None)
  if param is None or not param.param_values:raise FeatureRejected('This loader does not expose that IR slot.')
  for v in param.param_values:v.string_value=value
 expected=engine.model_signature(model);other=engine.model_signatures(engine.preset).copy();other[engine.model_signature(old)]-=1
 if not other[engine.model_signature(old)]:del other[engine.model_signature(old)]
 other[expected]+=1
 send_model(engine,cell.row,cell.column,model,engine.preset.bypass[cell.row].colBypass[cell.column])
 wait(engine,lambda:engine.model_signature(engine.model_at(engine.preset,cell.row,cell.column))==expected and engine.model_signatures(engine.preset)==other,'IR reference was not fully confirmed.')
 return engine.snapshot
