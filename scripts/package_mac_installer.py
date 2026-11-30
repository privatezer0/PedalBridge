"""Create a guided Mac package; distributable mode requires Developer ID signing.

Never installs the package or changes local services. Existing user state is not
part of the payload. An explicitly unsigned preview is for local review only.
"""
import argparse,pathlib,plistlib,subprocess,tempfile,html,sys,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
FORBIDDEN={'auth.json','connection.json','config.toml','ap.json','config.json','.codex','.ssh'}
def validate_deployment(app,minimum):
 magic={b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf'}
 def version(value):return tuple(int(v) for v in value.split('.'))+(0,)*(3-len(value.split('.')))
 for path in app.rglob('*'):
  if not path.is_file() or path.is_symlink():continue
  with path.open('rb') as stream:head=stream.read(4)
  if head not in magic:continue
  text=subprocess.check_output(['vtool','-show-build',str(path)],text=True,stderr=subprocess.DEVNULL)
  targets=re.findall(r'cmd LC_(?:BUILD_VERSION|VERSION_MIN_MACOSX).*?(?:minos|version)\s+(\d+(?:\.\d+)*)',text,re.S)
  if not targets or any(version(v)>version(minimum) for v in targets):raise ValueError('Native component requires newer macOS than the installer promises: '+str(path.relative_to(app)))
def validate_app(app,preview):
 info=plistlib.loads((app/'Contents/Info.plist').read_bytes())
 if info['CFBundleIdentifier']!='com.privatezero.pedalbridge':raise ValueError('Choose the PedalBridge application bundle.')
 for path in app.rglob('*'):
  if path.name in FORBIDDEN or path.suffix in {'.p12','.pem','.key','.mobileprovision'}:raise ValueError('Private runtime/signing state in payload: '+path.name)
 subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
 signature=subprocess.check_output(['codesign','--display','--verbose=4',str(app)],stderr=subprocess.STDOUT,text=True)
 if not preview and ('Authority=Developer ID Application:' not in signature or 'runtime' not in signature):raise ValueError('Distribution requires a hardened-runtime Developer ID Application signature. Apple Development is not a public distribution signature.')
 if not preview:validate_deployment(app,info.get('LSMinimumSystemVersion','14.0'))
 return info

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--app',type=pathlib.Path,default=ROOT/'build/PedalBridge.app');p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--installer-identity');p.add_argument('--notary-profile');p.add_argument('--unsigned-preview',action='store_true');a=p.parse_args()
 app=a.app.resolve();out=a.output.resolve()
 if str(out).startswith('/dev/') or out.suffix!='.pkg' or out.exists():p.error('Choose a new .pkg file, never a device or existing package.')
 if not a.unsigned_preview and not a.installer_identity:p.error('Provide your Developer ID Installer identity, or explicitly use --unsigned-preview for local review.')
 if a.unsigned_preview and (a.installer_identity or a.notary_profile):p.error('Unsigned previews cannot claim signing or notarization.')
 info=validate_app(app,a.unsigned_preview);out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='pedalbridge-pkg-') as tmp:
  w=pathlib.Path(tmp);component=w/'PedalBridge-component.pkg';payload=w/'payload'
  destination=payload/'Applications/PedalBridge.app';destination.parent.mkdir(parents=True)
  subprocess.run(['ditto',str(app),str(destination)],check=True)
  # Install only into Applications, even when another copy exists on a build or
  # backup volume. Never let Installer relocate the payload onto that copy.
  components=w/'components.plist'
  components.write_bytes(plistlib.dumps([dict(RootRelativeBundlePath='Applications/PedalBridge.app',BundleIsRelocatable=False,BundleIsVersionChecked=True,BundleOverwriteAction='upgrade')]))
  subprocess.run(['pkgbuild','--root',str(payload),'--component-plist',str(components),'--install-location','/','--identifier','com.privatezero.pedalbridge.installer','--version',info['CFBundleShortVersionString'],str(component)],check=True)
  (w/'welcome.html').write_text('<html><body><h1>Welcome to PedalBridge</h1><p>Connect your pedal to this Mac and control it from your tablet.</p><p>This installer adds PedalBridge to Applications. Your saved presets, studio audio settings and existing helper preferences are preserved.</p><p>Requires an Apple silicon Mac with macOS14 or later.</p>'+('<p><b>Local unsigned installer preview. Not approved for distribution.</b></p>' if a.unsigned_preview else '')+'</body></html>')
  (w/'conclusion.html').write_text('<html><body><h1>Ready to connect</h1><ol><li>Open PedalBridge from Applications.</li><li>Allow Bluetooth and Local Network access when macOS asks.</li><li>Connect Stadium or Quad Cortex to this Mac with a USB data cable.</li><li>Choose this Mac in the tablet app’s PedalBridge settings.</li></ol><p>Close the official desktop editor while the tablet is editing the same pedal.</p></body></html>')
  (w/'LICENSE.txt').write_text((ROOT/'LICENSE').read_text())
  xml='''<?xml version="1.0"?><installer-gui-script minSpecVersion="2"><title>PedalBridge</title><organization>Private Zero</organization><welcome file="welcome.html"/><license file="LICENSE.txt"/><conclusion file="conclusion.html"/><options customize="never" require-scripts="false" hostArchitectures="arm64"/><domains enable_anywhere="false" enable_currentUserHome="false" enable_localSystem="true"/><allowed-os-versions><os-version min="14.0"/></allowed-os-versions><choices-outline><line choice="default"/></choices-outline><choice id="default" title="PedalBridge"><pkg-ref id="com.privatezero.pedalbridge.installer"/></choice><pkg-ref id="com.privatezero.pedalbridge.installer" version="VERSION">PedalBridge-component.pkg</pkg-ref></installer-gui-script>'''.replace('VERSION',html.escape(info['CFBundleShortVersionString'],quote=True));(w/'Distribution.xml').write_text(xml)
  cmd=['productbuild','--distribution',str(w/'Distribution.xml'),'--package-path',str(w),'--resources',str(w)]
  if a.installer_identity:cmd+=['--sign',a.installer_identity,'--timestamp']
  subprocess.run(cmd+[str(out)],check=True)
 if not a.unsigned_preview:
  subprocess.run(['pkgutil','--check-signature',str(out)],check=True)
  if a.notary_profile:
   subprocess.run(['xcrun','notarytool','submit',str(out),'--keychain-profile',a.notary_profile,'--wait'],check=True)
   subprocess.run(['xcrun','stapler','staple',str(out)],check=True)
   subprocess.run(['spctl','--assess','--type','install',str(out)],check=True)
 print(('UNSIGNED LOCAL PREVIEW: ' if a.unsigned_preview else 'SIGNED PACKAGE: ')+str(out))
if __name__=='__main__':main()
