"""Read only executable basenames using ToolHelp; never read command lines."""
import ctypes,pathlib,time
from ctypes import wintypes as w
_cache=(0,[])

def matches(kind,names):
    expected={'qc':{'cortex control.exe'},'stadium':{'helix stadium.exe'}}[kind]
    return any(pathlib.PureWindowsPath(n).name.casefold() in expected for n in names)

def running(kind):
    global _cache
    if time.monotonic()-_cache[0]>.5:
        class Entry(ctypes.Structure):
            _fields_=[('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),('heap',ctypes.c_size_t),('module',w.DWORD),('threads',w.DWORD),('parent',w.DWORD),('priority',w.LONG),('flags',w.DWORD),('name',w.WCHAR*260)]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateToolhelp32Snapshot.argtypes=[w.DWORD,w.DWORD];kernel.CreateToolhelp32Snapshot.restype=w.HANDLE
        kernel.Process32FirstW.argtypes=[w.HANDLE,ctypes.POINTER(Entry)];kernel.Process32NextW.argtypes=[w.HANDLE,ctypes.POINTER(Entry)];kernel.CloseHandle.argtypes=[w.HANDLE]
        handle=kernel.CreateToolhelp32Snapshot(2,0);names=[]
        if handle==ctypes.c_void_p(-1).value:return False
        try:
            entry=Entry();entry.size=ctypes.sizeof(entry);ok=kernel.Process32FirstW(handle,ctypes.byref(entry))
            while ok:names.append(entry.name);ok=kernel.Process32NextW(handle,ctypes.byref(entry))
        finally:kernel.CloseHandle(handle)
        _cache=(time.monotonic(),names)
    return matches(kind,_cache[1])
