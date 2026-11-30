"""Windows WinMM output bound to USB ancestry; never choose by a port label alone."""
import ctypes,hashlib,re,uuid
from ctypes import wintypes as w

def physical_usb(interface):
    cfg=ctypes.WinDLL('cfgmgr32');api=ctypes.WinDLL('setupapi')
    class Interface(ctypes.Structure):_fields_=[('size',w.DWORD),('guid',ctypes.c_ubyte*16),('flags',w.DWORD),('reserved',ctypes.c_size_t)]
    class Device(ctypes.Structure):_fields_=[('size',w.DWORD),('guid',ctypes.c_ubyte*16),('node',w.DWORD),('reserved',ctypes.c_size_t)]
    api.SetupDiCreateDeviceInfoList.argtypes=[ctypes.c_void_p,ctypes.c_void_p];api.SetupDiCreateDeviceInfoList.restype=ctypes.c_void_p
    api.SetupDiOpenDeviceInterfaceW.argtypes=[ctypes.c_void_p,w.LPCWSTR,w.DWORD,ctypes.POINTER(Interface)]
    api.SetupDiGetDeviceInterfaceDetailW.argtypes=[ctypes.c_void_p,ctypes.POINTER(Interface),ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD),ctypes.POINTER(Device)]
    api.SetupDiDestroyDeviceInfoList.argtypes=[ctypes.c_void_p]
    handle=api.SetupDiCreateDeviceInfoList(None,None)
    if handle in (None,ctypes.c_void_p(-1).value):return None
    try:
        endpoint=Interface();endpoint.size=ctypes.sizeof(endpoint)
        if not api.SetupDiOpenDeviceInterfaceW(handle,interface,0,ctypes.byref(endpoint)):return None
        size=w.DWORD();device=Device();device.size=ctypes.sizeof(device)
        api.SetupDiGetDeviceInterfaceDetailW(handle,ctypes.byref(endpoint),None,0,ctypes.byref(size),None)
        if not 8<=size.value<=16384:return None
        detail=ctypes.create_string_buffer(size.value)
        ctypes.cast(detail,ctypes.POINTER(w.DWORD))[0]=8 if ctypes.sizeof(ctypes.c_void_p)==8 else 6
        if not api.SetupDiGetDeviceInterfaceDetailW(handle,ctypes.byref(endpoint),detail,size,ctypes.byref(size),ctypes.byref(device)):return None
        node=w.ULONG(device.node)
    finally:api.SetupDiDestroyDeviceInfoList(handle)
    cfg.CM_Get_Device_IDW.argtypes=[w.ULONG,w.LPWSTR,w.ULONG,w.ULONG]
    for _ in range(12):
        name=ctypes.create_unicode_buffer(2048)
        if cfg.CM_Get_Device_IDW(node,name,2048,0):return None
        match=re.fullmatch(r'USB\\(VID_[0-9A-F]{4}&PID_[0-9A-F]{4})\\([^\\&]+)',name.value,re.I)
        if match:return match[1].upper(),hashlib.sha256(match[2].encode()).hexdigest()
        parent=w.ULONG()
        if cfg.CM_Get_Parent(ctypes.byref(parent),node,0):return None
        node=parent
    return None

def outputs():
    winmm=ctypes.WinDLL('winmm');message=winmm.midiOutMessage
    message.argtypes=[ctypes.c_void_p,w.UINT,ctypes.c_size_t,ctypes.c_size_t];message.restype=w.UINT
    result=[]
    for index in range(winmm.midiOutGetNumDevs()):
        size=w.DWORD()
        if message(index,0x80d,ctypes.addressof(size),0) or not 2<=size.value<=4096:continue
        text=ctypes.create_unicode_buffer(size.value//2+1)
        if message(index,0x80c,ctypes.addressof(text),size.value):continue
        identity=physical_usb(text.value)
        if identity:result.append((index,identity))
    return result

def inspect_stadium():
    from .windows_devices import usb_interfaces,usb_identity
    identities={usb_identity(i) for i in usb_interfaces()}-{None}
    matches=[(index,device) for index,(vidpid,device) in outputs() if vidpid.startswith('VID_0E41&') and device in identities]
    return {'online':True,'device':matches[0][1],'port':matches[0][0]} if len(matches)==1 else {'online':False}

def send_packets(index,packets):
    if not 1<=len(packets)<=2 or any(len(p)!=3 or not 0xb0<=p[0]<=0xbf or any(type(b) is not int or not 0<=b<=127 for b in p[1:]) for p in packets):raise ValueError('Unsupported USB MIDI operation')
    winmm=ctypes.WinDLL('winmm');handle=ctypes.c_void_p()
    winmm.midiOutOpen.argtypes=[ctypes.POINTER(ctypes.c_void_p),w.UINT,ctypes.c_size_t,ctypes.c_size_t,w.DWORD]
    winmm.midiOutShortMsg.argtypes=[ctypes.c_void_p,w.DWORD];winmm.midiOutClose.argtypes=[ctypes.c_void_p]
    if winmm.midiOutOpen(ctypes.byref(handle),index,0,0,0):raise RuntimeError('USB MIDI is busy. Close any other editors, then reconnect.')
    try:
        for p in packets:
            if winmm.midiOutShortMsg(handle,p[0]|p[1]<<8|p[2]<<16):raise RuntimeError('The pedal did not accept USB MIDI. Nothing was retried.')
    finally:winmm.midiOutClose(handle)

def send_stadium(device,packets):
    match=inspect_stadium()
    if not match.get('online') or match['device']!=device:raise RuntimeError('Matching Stadium USB MIDI disconnected')
    send_packets(match['port'],packets);return {'sent':True}

def send_qc(hid,action,channel,value):
    from .qc_midi_controls import control
    cc,amount=control(action,value)
    if type(channel) is not int or not 1<=channel<=16:raise ValueError('Invalid QC MIDI channel')
    path=hid['path'].decode() if isinstance(hid['path'],bytes) else hid['path']
    expected=physical_usb(path)
    matches=[index for index,identity in outputs() if identity==expected and identity[0]=='VID_152A&PID_880A']
    if expected is None or len(matches)!=1:raise RuntimeError('Matching Quad Cortex USB MIDI unavailable')
    send_packets(matches[0],[[0xb0+channel-1,cc,amount]])
