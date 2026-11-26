"""Restricted QC tuner/tap through the raw MIDI node on the SAME USB ancestor."""
import os,re,stat
from pathlib import Path

def usb_ancestor(node):
 for p in (node,*node.parents):
  try:
   if (p/'idVendor').read_text().strip()=='152a' and (p/'idProduct').read_text().strip()=='880a':return p
  except OSError:pass
 return None

def endpoint(hid,sysroot=Path('/sys')):
 raw=Path(os.fsdecode(hid['path'])).name
 if re.fullmatch(r'hidraw\d+',raw):node=(sysroot/'class/hidraw'/raw/'device').resolve()
 else:
  from .quad_cortex import linux_editor_node
  node=linux_editor_node(hid,sysroot)
  if not node:raise RuntimeError('Unknown QC HID path')
 physical=usb_ancestor(node)
 if physical is None:raise RuntimeError('QC USB ancestry unavailable')
 matches=[]
 for midi in (sysroot/'class/sound').glob('midiC*D*'):
  if re.fullmatch(r'midiC\d+D\d+',midi.name) and usb_ancestor((midi/'device').resolve())==physical:matches.append(midi.name)
 if len(matches)!=1:raise RuntimeError('Connect one QC raw MIDI endpoint on the selected USB device')
 return matches[0]

def send(hid,action,channel,value):
 if action not in ('tap','tuner') or type(channel) is not int or not 1<=channel<=16 or type(value) is not int or value not in (0,1):raise ValueError('Invalid QC performance control')
 name=endpoint(hid);path=Path('/dev/snd')/name;fd=os.open(path,os.O_WRONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
 try:
  if not stat.S_ISCHR(os.fstat(fd).st_mode) or endpoint(hid)!=name:raise RuntimeError('QC MIDI identity changed')
  packet=bytes((0xb0+channel-1,44 if action=='tap' else 45,127 if value else 0))
  if os.write(fd,packet)!=3:raise RuntimeError('QC MIDI send incomplete; nothing was retried')
 finally:os.close(fd)
