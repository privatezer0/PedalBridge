"""Looper X transport: named MIDI intents plus actual native status readback."""
import hashlib,json,time
from pyquadcortex.protocol import enums
from pedalbridge.qc_engine.editor_features import FeatureRejected
ACTIONS={'looperState','looperControl'}
CONTROLS={'record':'looperRecord','play':'looperPlay','undo':'looperUndo','duplicate':'looperDuplicate','oneShot':'looperOneShot','half':'looperHalf','reverse':'looperReverse','recordRelease':'looperRecordRelease','punch':'looperPunch','punchRelease':'looperPunchRelease'}
def read(engine):
 message=engine.q.looper(timeout=3);p=message.status
 data=dict(state=int(p.state),length=int(p.loop_length),undo=int(p.undo_count),redo=bool(p.redo_available),reverse=bool(p.in_reverse),half=bool(p.half_speed),oneShot=bool(p.one_shot),armed=bool(p.armed),waiting=bool(message.sync_start_waiting or p.waiting_for_cycle))
 data['punch']=p.state==10
 try:name=enums.LooperState(p.state).name.replace('_',' ').title()
 except ValueError:name={9:'Duplicating',10:'Punch recording'}.get(p.state,'State '+str(p.state))
 if data['waiting']:name='Waiting for loop boundary'
 progress=float(p.progress)
 cells=[(r.row if r.HasField('row') else ri,m.column if m.HasField('column') else ci,m) for ri,r in enumerate(engine.preset.chains) for ci,m in enumerate(r.models) if m.hash==27000]
 model=cells[0][2] if cells else None
 mode_index=14 if data['state'] in (2,6) else 13
 mode=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==mode_index),None) if model else None
 momentary=bool(mode and mode.param_values and mode.param_values[min(getattr(engine,'scene',0) if mode.scene_mode else 0,len(mode.param_values)-1)].float_value<.5)
 punch_mode=next((p for i,p in enumerate(model.params) if (p.index if p.HasField('index') else i)==16),None) if model else None
 punch_momentary=bool(punch_mode and punch_mode.param_values and punch_mode.param_values[0].float_value<.5)
 signature=hashlib.sha256(json.dumps({**data,'recordMomentary':momentary,'punchMomentary':punch_momentary},sort_keys=True).encode()).hexdigest()
 return dict(**data,label=name,progress=progress if 0<=progress<=1 else 0,signature=signature,quantize=bool(message.quantize_enabled),available=bool(cells),row=cells[0][0] if cells else None,col=cells[0][1] if cells else None,recordMomentary=momentary,punchMomentary=punch_momentary)
def command(engine,b):
 before=read(engine)
 if b['action']=='looperState':return before
 if not before['available']:raise FeatureRejected('Add a Looper X block to this preset first. The 2-Track Looper uses different controls.')
 control=b.get('control')
 if control not in CONTROLS:raise FeatureRejected('Choose a supported Looper X control.')
 if b.get('loopSignature')!=before['signature']:raise FeatureRejected('Looper state changed. Refresh its controls before trying again.')
 if control=='recordRelease' and before['state'] not in (4,5,6):raise FeatureRejected('Recording is no longer active; release was not sent.')
 if control=='punchRelease' and before['state']!=10:raise FeatureRejected('Punch is no longer active; release was not sent.')
 if before['waiting'] and control!='duplicate':raise FeatureRejected('Looper is waiting for the loop boundary. Wait, or use Re-loop to finish the duplicate.')
 if not before['length'] and control not in ('record','recordRelease','half'):raise FeatureRejected('Record a loop before using this control.')
 engine.midi(CONTROLS[control],0 if control in ('recordRelease','punchRelease') else 1)
 def confirmed(after):
  if control in ('reverse','half','oneShot'):return after[control]!=before[control]
  if control in ('punch','punchRelease'):return after['state']!=before['state'] and after['state'] in (1,2,10)
  if control=='recordRelease':return after['state'] in (1,2)
  if control=='record':return after['state']!=before['state'] and after['state'] in (1,2,4,5,6)
  if control=='play':return after['state']!=before['state'] and after['state'] in (1,2)
  if control=='duplicate':return after['length']!=before['length'] or after['undo']!=before['undo'] or after['waiting']!=before['waiting'] or after['state']!=before['state'] and after['state'] in (4,5,6)
  if control=='undo':return any(after[k]!=before[k] for k in ('undo','redo','length','state'))
  return False
 deadline=time.monotonic()+3
 while True:
  after=read(engine)
  if confirmed(after):return after
  if time.monotonic()>=deadline:raise RuntimeError('Looper command was sent but the pedal did not confirm its new state. Nothing was retried; refresh before editing again.')
  time.sleep(.03)
