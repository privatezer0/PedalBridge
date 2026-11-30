"""Local official-editor priority. Never inspect arguments, kill apps or change settings."""
import functools,subprocess,sys,time

SUFFIXES={'stadium':('/Helix Stadium.app/Contents/MacOS/Helix Stadium',),
          'qc':('/Cortex Control.app/Contents/MacOS/Cortex Control',)}

def matches_editor(kind,executables):
    return any(line.strip().endswith(SUFFIXES[kind]) for line in executables.splitlines())

_cache=(0.0,'')
def running_editor(kind):
    global _cache
    if sys.platform=='win32':
        from .windows_editors import running
        return running(kind)
    if sys.platform!='darwin':return False
    now=time.perf_counter()
    if now-_cache[0]>.5:
        try:
            result=subprocess.run(['/bin/ps','-axo','comm='],capture_output=True,text=True,timeout=1,check=True)
            _cache=(now,result.stdout)
        except (OSError,subprocess.SubprocessError):return False
    return matches_editor(kind,_cache[1])
