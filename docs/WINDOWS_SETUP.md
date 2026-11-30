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
Bluetooth**. Windows' standard app Bluetooth APIs do not expose the same LE L2CAP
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
