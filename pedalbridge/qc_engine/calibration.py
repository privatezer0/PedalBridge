"""Explicit expression calibration; never invent or auto-save a physical sweep."""
import secrets,time
from pedalbridge.qc_engine.physical_io import read
from pedalbridge.qc_engine.editor_features import FeatureRejected
from pyquadcortex.protocol.proto import ProductionAutomation_pb2 as pa
ACTIONS={'calibrationState','calibrationStart','calibrationSave'}
def state(engine,pedal):
 message=read(engine.q);port=next((p for p in message.settings.exp_port if p.exp_port_id==pedal),None)
 if port is None:raise FeatureRejected('Expression input is unavailable.')
 tracker=getattr(engine,'calibration_session',None)
 owned=bool(tracker and tracker['pedal']==pedal and port.calibrating)
 if owned and port.plugged:tracker['minimum']=min(tracker['minimum'],port.level);tracker['maximum']=max(tracker['maximum'],port.level)
 return dict(pedal=pedal,plugged=bool(port.plugged),position=float(port.level),calibrating=bool(port.calibrating),owned=owned,minimum=tracker['minimum'] if owned else None,maximum=tracker['maximum'] if owned else None,canSave=bool(owned and tracker['minimum']<=.1 and tracker['maximum']>=.9),token=tracker['token'] if owned else None)
def command(engine,b):
 pedal=b.get('pedal',1)
 if type(pedal) is not int or pedal not in (1,2):raise FeatureRejected('Choose EXP1 or EXP2.')
 before=state(engine,pedal);action=b['action']
 if action=='calibrationState':return before
 if not before['plugged']:raise FeatureRejected('Connect an expression pedal before calibrating.')
 if action=='calibrationStart':
  if before['calibrating']:raise FeatureRejected('Calibration is already active. Finish the existing calibration first.')
  engine.calibration_session=dict(pedal=pedal,token=secrets.token_hex(16),minimum=1.,maximum=0.)
 elif action=='calibrationSave':
  if not before['owned'] or b.get('token')!=before['token'] or not before['canSave']:raise FeatureRejected('Move fully from heel to toe before saving this calibration.')
 else:raise FeatureRejected('Unsupported calibration operation.')
 msg=pa.IOSettingsMessage(action=pa.MessageAction.UPDATE);msg.settings.exp_port.add(exp_port_id=pedal,calibrating=action=='calibrationStart');engine.q._t.send(msg)
 deadline=time.monotonic()+4
 while True:
  result=state(engine,pedal)
  if result['calibrating']==(action=='calibrationStart'):
   if action=='calibrationSave':engine.calibration_session=None
   return result
  if time.monotonic()>=deadline:raise RuntimeError('The pedal did not confirm calibration state. Nothing was retried; inspect its calibration screen.')
