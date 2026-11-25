#!/usr/bin/python3
"""Boot-time bridge supervisor. Discovery never edits pedals or replays writes."""
import json,os,signal,subprocess,sys,time
from pathlib import Path
from pedalbridge.discovery import discover
running=True;child=None
def stop(*_):
 global running
 running=False
 if child and child.poll() is None:child.terminate()
def launch(c):
 args=[sys.executable,'-m','pedalbridge','--state','/var/lib/pedalbridge','--route',c['route'],'--advertise-host','pedalbridge.local','--dashboard-port','9090']
 if c['host']:args+=['--stadium-host',c['host'],'--stadium-port',str(c['port'])]
 return subprocess.Popen(args)
def finish(p):
 if p.poll() is None:p.terminate()
 try:p.wait(timeout=10)
 except subprocess.TimeoutExpired:p.kill();p.wait()
def main():
 global child
 for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,stop)
 c=json.loads(Path('/etc/pedalbridge/config.json').read_text());child=launch(c);last=0
 try:
  while running:
   if child.poll() is not None:return child.returncode or 1
   if not c['host'] and time.monotonic()-last>10:
    last=time.monotonic()
    try:
     rows=discover(timeout=2);choices={(r['host'],r['port']) for r in rows if c['route']=='automatic' or (r['route']=='USB')==(c['route']=='usb')}
     if len(choices)==1 and running:
      c['host'],c['port']=next(iter(choices));finish(child);child=launch(c)
    except Exception:pass
   time.sleep(.3)
 finally:finish(child)
if __name__=='__main__':sys.exit(main())
