"""Windows beta host. The relay/protocol/engines are shared with Mac and Pi."""
import argparse,json,os,pathlib,subprocess,sys,time

def worker_command(state,dashboard=False):
    prefix=[sys.executable,'--server'] if getattr(sys,'frozen',False) else [sys.executable,str(pathlib.Path(__file__).resolve()),'--server']
    return prefix+['--state',str(state),'--local-pairing']+(['--dashboard-port','9090'] if dashboard else [])

def main():
    if '--server' in sys.argv:
        sys.argv.remove('--server')
        from pedalbridge.__main__ import main as serve
        serve();return
    if '--self-test' in sys.argv:
        from pedalbridge.security import Identity
        from pedalbridge.server import Bridge,Target
        from pedalbridge.quad_cortex import QuadCortex
        from pedalbridge import windows_devices,windows_midi
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            identity=Identity(directory)
            assert len(identity.pin)==64
        print('Windows runtime, TLS identity and pedal engines load successfully. No pedals opened.');return
    import tkinter as tk
    from tkinter import ttk,messagebox
    from pedalbridge.__main__ import state_directory
    from pedalbridge.security import private_write
    state=state_directory();state.mkdir(parents=True,exist_ok=True)
    window=tk.Tk();window.title('PedalBridge — Windows Beta');window.geometry('680x440');window.minsize(620,400)
    style=ttk.Style();style.theme_use('clam');style.configure('TLabel',font=('Segoe UI',11));style.configure('TButton',font=('Segoe UI',10),padding=8)
    frame=ttk.Frame(window,padding=24);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='PedalBridge',font=('Segoe UI',24,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Windows beta · local network connection',foreground='#555555').pack(anchor='w',pady=(0,14))
    ttk.Label(frame,text='Connect Quad Cortex or Stadium to this PC by USB.\nKeep your tablet and PC on the same network.\nBluetooth tablet connections are not included in this beta.',wraplength=600).pack(anchor='w')
    status=tk.StringVar(value='Starting PedalBridge…');ttk.Label(frame,textvariable=status,wraplength=590).pack(anchor='w',pady=20)
    process=None;stopping=False;deadline=0;latest={};want_restart=False
    dashboard=tk.BooleanVar(value=False)
    def start():
        nonlocal process,stopping,latest
        if process and process.poll() is None:return
        (state/'stop-request').unlink(missing_ok=True);latest={};stopping=False
        process=subprocess.Popen(worker_command(state,dashboard.get()),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        status.set('Searching for pedals…')
    def stop(restart=False):
        nonlocal stopping,deadline,want_restart
        want_restart=restart
        if process and process.poll() is None:
            private_write(state/'stop-request',b'stop');stopping=True;deadline=time.monotonic()+25
        elif restart:start()
    def copy():
        link=latest.get('pairingLink')
        if not link:messagebox.showinfo('PedalBridge','Wait for PedalBridge to start, then try again.');return
        window.clipboard_clear();window.clipboard_append(link)
    buttons=ttk.Frame(frame);buttons.pack(anchor='w')
    for text,callback in [('Start',start),('Stop',stop),('Restart',lambda:stop(True)),('Copy connection link',copy)]:ttk.Button(buttons,text=text,command=callback).pack(side='left',padx=(0,8))
    ttk.Label(frame,text='USB and local network beta. Bluetooth and the web dashboard are not included.',wraplength=590).pack(anchor='w',pady=14)
    def tick():
        nonlocal latest,stopping,want_restart
        if process and process.poll() is None:
            if stopping:
                status.set('Stopping safely…')
                if time.monotonic()>deadline:status.set('Still stopping. Close other editors and try again; no commands will be replayed.')
            else:
                try:
                    data=json.loads((state/'status.json').read_text());latest=data
                    qc=data.get('quadCortex',{});stadium='Connected · '+str(data.get('upstream','USB')) if data.get('connected') else 'Searching / not connected'
                    status.set('Stadium: '+stadium+'\nQuad Cortex: '+('Connected · USB' if qc.get('connected') else 'Searching / not connected'))
                except (OSError,ValueError):pass
        elif process:
            if stopping:
                stopping=False;status.set('PedalBridge stopped.')
                if want_restart:want_restart=False;start()
            else:status.set('PedalBridge stopped. Another copy may be running, or a network port is busy. Close the other copy and click Start.')
        window.after(1000,tick)
    def close():
        if process and process.poll() is None:
            if not messagebox.askyesno('Stop PedalBridge?','Closing PedalBridge disconnects the tablet. Stop and close?'):return
            stop()
            def wait():
                if process.poll() is None:window.after(200,wait)
                else:window.destroy()
            wait()
        else:window.destroy()
    window.protocol('WM_DELETE_WINDOW',close);start();tick();window.mainloop()

if __name__=='__main__':main()
