"""Per-user direct USB intent, shared with Mac PedalBridge. Never a network service.

Only an active direct editor holds the advisory lock. Presence checks do not.
Closing/crashing releases it in the kernel; an old file alone never blocks USB.
"""
import os,sys
from pathlib import Path

def lock_path():return Path.home()/'Library/Application Support/QCPad Mac/direct-usb.lock'

class DirectUSBLease:
 def __init__(self,path=None):self.path=Path(path) if path else lock_path();self.fd=None
 def acquire(self):
  if self.fd is not None:return
  import fcntl
  self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  fd=os.open(self.path,os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BaseException:os.close(fd);raise RuntimeError('Another QCPad direct USB session is using Quad Cortex. Close it before connecting.') from None
  self.fd=fd
 def release(self):
  if self.fd is not None:os.close(self.fd);self.fd=None

def direct_usb_requested(path=None):
 if path is None and sys.platform!='darwin':return False
 import fcntl
 try:fd=os.open(Path(path) if path else lock_path(),os.O_RDWR|getattr(os,'O_NOFOLLOW',0))
 except FileNotFoundError:return False
 try:
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return True
  fcntl.flock(fd,fcntl.LOCK_UN);return False
 finally:os.close(fd)
