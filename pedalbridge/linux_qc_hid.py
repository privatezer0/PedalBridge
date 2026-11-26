"""Linux HID-only transport for the already descriptor-verified QC interface.

Using hidraw avoids hidapi-libusb detaching the kernel HID interface. No USB
configuration, audio or MIDI interface is claimed or changed here.
"""
import os,select,threading
class LinuxHID:
    def __init__(self,path):
        self.fd=os.open(path,os.O_RDWR|os.O_NONBLOCK|os.O_CLOEXEC)
        self.lock=threading.Lock()
    def write(self,report):
        data=bytes(report)
        if len(data)!=129 or data[0]!=2:raise ValueError('Invalid Quad Cortex HID output report')
        with self.lock:
            if self.fd is None:raise OSError('Quad Cortex disconnected')
            count=os.write(self.fd,data)
        if count!=len(data):raise OSError('Incomplete Quad Cortex HID write; nothing was retried')
        return count
    def read(self,size,timeout=100):
        fd=self.fd
        if fd is None:raise OSError('Quad Cortex disconnected')
        if not select.select([fd],[],[],max(0,timeout)/1000)[0]:return b''
        try:return os.read(fd,size)
        except BlockingIOError:return b''
    def close(self):
        with self.lock:
            if self.fd is not None:os.close(self.fd);self.fd=None
