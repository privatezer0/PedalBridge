"""2-Track capability boundary; catalog presence is not independent DSP support.

CorOS4.1.1 exposes hidden model27002 and accepts its parameter writes, but native
spare tests changed the shared Looper X flags/buffer after returning to that model.
Do not enable controls or unhide the model on the strength of parameter echoes.
"""
from pedalbridge.qc_engine.editor_features import FeatureRejected
ACTIONS={'twoTrackState','twoTrackControl'}
def state(engine,target=None):
 return dict(available=False,supported=False,firmware=getattr(engine,'firmware',''),tracks=[],reason='Independent 2-Track Looper control is unavailable on this firmware. Looper X is supported.')
def command(engine,b):
 if b['action']=='twoTrackState':return state(engine)
 raise FeatureRejected('2-Track Looper is unavailable on this firmware. No control was sent; use Looper X.')
