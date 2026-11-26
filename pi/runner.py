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
 args=[sys.executable,'-m','pedalbridge','--state','/var/lib/pedalbridge','--route',c['route'],'--advertise-host','pedalbridge.local','--dashboard-port','9090','--local-pairing','--bluetooth']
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
   time.sleep(.3)
 finally:finish(child)
if __name__=='__main__':sys.exit(main())
