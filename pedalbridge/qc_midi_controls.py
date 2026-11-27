"""Named, bounded USB MIDI actions from the Quad Cortex 4.1.1 manual.

This is deliberately not a generic CC sender. Endpoint identity is checked by
platform transports and values here are UI actions, never arbitrary MIDI bytes.
"""
TOGGLES={'looperRecord':53,'looperPlay':54,'looperUndo':56,'looperDuplicate':49,'looperOneShot':50,'looperHalf':51,'looperPunch':52,'looperReverse':55}
def control(action,value):
 if type(value) is not int:raise ValueError('Invalid QC performance value')
 if action in ('tap','tuner','looperEditor') and value in (0,1):return (dict(tap=44,tuner=45,looperEditor=48)[action],127 if value else 0)
 if action in ('looperRecordRelease','looperPunchRelease') and value==0:return (53 if action=='looperRecordRelease' else 52),0
 if action in TOGGLES and value==1:return TOGGLES[action],127
 raise ValueError('Invalid QC performance control')
