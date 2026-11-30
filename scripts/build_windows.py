"""Run on Windows x64 (including CI); no signing credentials or owner state."""
import pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1];out=root/'build/WindowsBeta'
root.joinpath('build/WindowsBeta').mkdir(parents=True,exist_ok=True)
if sys.platform!='win32':raise SystemExit('Build this installer on Windows; use the Windows beta workflow.')
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','PedalBridge','--paths',str(root),'--paths',str(root/'third_party/pyquadcortex'),'--collect-all','pyquadcortex','--hidden-import','hid','--hidden-import','tkinter','--hidden-import','tornado.platform.asyncio','--add-data',str(root/'pedalbridge/windows_inventory.ps1')+';pedalbridge','--distpath',str(out/'dist'),'--workpath',str(out/'temp'),'--specpath',str(out),str(root/'windows/app.py')],check=True)
subprocess.run([str(out/'dist/PedalBridge/PedalBridge.exe'),'--self-test'],check=True,timeout=30)
subprocess.run([sys.executable,str(root/'scripts/bundle_notices.py'),str(out/'dist/PedalBridge/ThirdPartyNotices')],check=True)
compiler=pathlib.Path(r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe')
subprocess.run([str(compiler),str(root/'windows/setup.iss')],check=True)
