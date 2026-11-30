"""Per-configuration kernel lock; never identify a worker by a stale PID file."""
import os,sys

def lock_process(path):
    stream=open(path,'a+b');os.chmod(path,0o600)
    try:
        if sys.platform=='win32':
            import msvcrt
            if os.fstat(stream.fileno()).st_size==0:stream.write(b'\0');stream.flush()
            stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return stream
    except OSError:
        stream.close()
        raise RuntimeError('PedalBridge is already running for this configuration') from None
