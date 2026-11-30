#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BUILD=${PEDALBRIDGE_BUILD:-$ROOT/build}
export PYINSTALLER_CONFIG_DIR="${PYINSTALLER_CONFIG_DIR:-$ROOT/work/pyinstaller-cache}"
IDENTITY=${CODE_SIGN_IDENTITY:-Apple Development}
export MACOSX_DEPLOYMENT_TARGET=14.0
mkdir -p "$BUILD"
"$ROOT/work/venv/bin/python" -m PyInstaller --noconfirm --clean --onedir --name pedalbridge-server --paths "$ROOT" --paths "$ROOT/third_party/pyquadcortex" --collect-all pyquadcortex --hidden-import hid --distpath "$BUILD/server" --workpath "$BUILD/pyinstaller" --specpath "$BUILD" "$ROOT/scripts/server_entry.py" > "$ROOT/work/packaging.log" 2>&1
APP="$BUILD/PedalBridge.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
ditto "$BUILD/server/pedalbridge-server" "$APP/Contents/Resources/Server"
"$ROOT/work/venv/bin/python" "$ROOT/scripts/bundle_notices.py" "$APP/Contents/Resources/ThirdPartyNotices"
cp "$ROOT/README.md" "$ROOT/ACKNOWLEDGMENTS.md" "$ROOT/LICENSE" "$APP/Contents/Resources/"
cp "$ROOT/assets/brand/pedalbridge-icon.png" "$APP/Contents/Resources/"
ICONSET="$BUILD/PedalBridge.iconset"
mkdir -p "$ICONSET"
for SIZE in 16 32 128 256 512; do
 sips -z "$SIZE" "$SIZE" "$ROOT/assets/brand/pedalbridge-icon.png" --out "$ICONSET/icon_${SIZE}x${SIZE}.png" >/dev/null
 DOUBLE=$((SIZE * 2))
 sips -z "$DOUBLE" "$DOUBLE" "$ROOT/assets/brand/pedalbridge-icon.png" --out "$ICONSET/icon_${SIZE}x${SIZE}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/PedalBridge.icns"
swiftc -target arm64-apple-macos14.0 -module-cache-path "$ROOT/work/module-cache" -parse-as-library -O "$ROOT/mac/App.swift" "$ROOT/mac/SetupView.swift" "$ROOT/mac/Bluetooth.swift" "$ROOT/mac/BluetoothStreams.swift" -o "$APP/Contents/MacOS/PedalBridge"
swiftc -target arm64-apple-macos14.0 -module-cache-path "$ROOT/work/module-cache" -O "$ROOT/mac/MIDI.swift" -o "$APP/Contents/Resources/pedalbridge-midi"
swiftc -target arm64-apple-macos14.0 -module-cache-path "$ROOT/work/module-cache" -O "$ROOT/mac/QCMIDI.swift" -o "$APP/Contents/Resources/pedalbridge-qc-midi"
python3 - "$APP" <<'PY'
import pathlib,plistlib,sys
app=pathlib.Path(sys.argv[1]);info=dict(CFBundleName='PedalBridge',CFBundleDisplayName='PedalBridge',CFBundleIdentifier='com.privatezero.pedalbridge',CFBundleExecutable='PedalBridge',CFBundlePackageType='APPL',CFBundleShortVersionString='0.5.3',CFBundleVersion='27',LSMinimumSystemVersion='14.0',NSHighResolutionCapable=True,NSLocalNetworkUsageDescription='Connect your tablet to PedalBridge and discover your pedals on your local network.',NSBonjourServices=['_pedalbridge._tcp','_stadiumserver._tcp'])
info['NSBluetoothAlwaysUsageDescription']='Connect nearby tablets to your pedals over Bluetooth.'
info['CFBundleIconFile']='PedalBridge'
(app/'Contents/Info.plist').write_bytes(plistlib.dumps(info))
PY
python3 - "$APP" "$IDENTITY" <<'PY'
import pathlib,subprocess,sys
app=pathlib.Path(sys.argv[1]);identity=sys.argv[2]
distribution=identity.startswith('Developer ID Application:')
signing=['codesign','--force','--sign',identity]+(['--timestamp','--options','runtime'] if distribution else ['--timestamp=none'])
magic={b'\xfe\xed\xfa\xce',b'\xce\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca',b'\xca\xfe\xba\xbf'}
for p in app.rglob('*'):
 if p.is_file() and not p.is_symlink():
  with p.open('rb') as f:head=f.read(4)
  if head in magic:subprocess.run(signing+[str(p)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
subprocess.run(signing+[str(app)],check=True)
subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
PY
printf '%s\n' "$APP"
