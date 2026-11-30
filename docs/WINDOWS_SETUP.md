# PedalBridge for Windows — beta

This test build runs on 64-bit Windows 10 (22H2) and Windows 11. It includes its
own runtime; you do not need to install Python. It is an unsigned beta installer.
It is not yet qualified on physical Windows pedal hardware.

1. Run **PedalBridge-Windows-0.5.3-beta.1-x64-Setup.exe**.
2. Connect your Quad Cortex or Stadium to the PC by USB. Close other pedal editors.
3. Open PedalBridge. It starts searching automatically.
4. Keep the tablet and PC on the same local network. Use the tablet client's
   network PedalBridge connection/connection link. **Copy connection link** is
   provided for clients that require it. The Bluetooth-only nearby list cannot
   connect to this Windows build. Current tablet network setup must be checked
   with the owner's installed clients before claiming an end-to-end pass.
5. If Windows asks about network access, allow your private home network only.

Stadium uses its USB network interface where Windows exposes a matching adapter;
otherwise its local Wi-Fi connection can be used. Matrix requires matching
physical Stadium USB MIDI. Quad Cortex connects to the PC by USB/HID.
This installer does not replace pedal drivers or change audio devices or gain.
If a driver is missing, install the manufacturer's Windows driver normally.

## What is different from Mac and Pi?

This first Windows beta uses the local network between tablet and PC, **not
Bluetooth**. Current QCPad only exposes its Bluetooth helper picker; a tablet
network-connection setup option is still needed for normal Windows use. The
existing native network engine is retained, but the missing setup UI is not
provided by installing this helper. Do not advertise end-to-end QCPad Windows
compatibility until that client addition is built and tested. Windows' standard app Bluetooth APIs do not expose the same LE L2CAP
stream used by the existing clients. Bluetooth support needs a separate transport
and client update; it is not enabled by installing a newer Bluetooth driver.
The troubleshooting web dashboard and Pi Wi-Fi setup are not included.

PedalBridge starts when opened. Stop and Restart are in its window; closing it
asks before disconnecting the tablet. Settings and private backups remain under
your Windows account's LocalAppData/PedalBridge/State. Uninstalling leaves these
settings and backups intact. There is no automatic login startup in this beta.

## Checks for tonight

- Fresh install, ordinary launch, stop/restart, uninstall/reinstall with settings retained.
- Tablet network discovery/link connection with iPad and Android, reconnect and PC sleep/wake.
- QC USB identity, live grid/readback, guarded editing on a new spare and restoration.
- Stadium USB/network identity, Wi-Fi fallback and USB-only Matrix gating.
- Knobs, sliders, block/split moves, undo/redo and preset export/import on spares.
- Close any other editors to reconnect; verify affected-pedal yielding only.
- Two pedals together; two physical pedals of the same kind must not be guessed.
- Manufacturer driver unavailable, USB disconnect, network loss and plain-language messages.

No physical Windows hardware checks have passed yet. Mac/Pi installers and all
iOS/Android app builds are unchanged by this beta packaging.

Technical references: [Microsoft Bluetooth socket APIs](https://learn.microsoft.com/en-us/windows/win32/bluetooth/bluetooth-and-socket),
[USB MIDI interface identity](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/drv-querydeviceinterface).

## Build receipt — November 30, 2026

Native Windows Server 2022/x64 runner: all 12 Windows host tests passed, including
read-only PnP/WinMM/process inventory, independent process locking, real TLS
connection/status and real asynchronous ZeroMQ request/reply. PyInstaller built
the runtime; Inno Setup built the per-user installer. Silent installation and
both packaged and installed runtime self-checks passed. These are not real pedal,
consumer Windows 10/11, tablet, UI interaction or latency qualifications.

Source: `f2832d063c706cc176e1868adc58af4d35c04c3e`.
[Native build](https://github.com/privatezer0/PedalBridge/actions/runs/46533944752).
Mac regression run: 292 tests, 291 passed and one Windows-native test skipped.
An earlier native-inventory timeout was fixed; the final native run passed.

Installer: `PedalBridge-Windows-0.5.3-beta.1-x64-Setup.exe`, 19,493,235 bytes.
SHA256: `b1bf9e23fe547d6408c4df3ccaeb6ffabafc1a82f5074190ca91f084f7279582`.
Unsigned beta; no Windows signing certificate is bundled. No credentials or
personal state are included. The validated Mac and Pi delivery files are retained.
Normal QCPad tablet network setup and physical USB/Matrix/performance checks remain
open for tonight. No public stable Windows release is claimed.
