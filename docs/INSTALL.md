# Install PedalBridge

No installer contains a developer account, Wi-Fi credentials, pairing identity,
SSH host key, tablet token or Codex login. Each installation creates its own state.

## Mac (Apple silicon, macOS 14 or later)

Open the signed **PedalBridge-Mac-0.5.3-build27-arm64.pkg** and follow the
installer. The package is Developer ID signed, Apple notarized and stapled. Open
PedalBridge in Applications; the first-run guide covers cable connections,
Bluetooth permission and choosing this Mac from your tablet. The guide appears
once and can be reopened with **Setup guide**. PedalBridge starts its connection
when opened; keep it open while controlling a pedal.

Allow Bluetooth/Local Network access when macOS asks. Stadium can use USB or
its Wi-Fi; Matrix Mixer needs USB. Quad Cortex needs USB. Close other editors
using the same pedal. Existing presets, helper identity and studio audio settings
remain outside the installer payload. See [installer checks](MAC_INSTALLER.md).

## Raspberry Pi — stock OS and guided setup

Use **official Raspberry Pi OS Lite (64-bit)** and the
[guided PedalBridge installer](PI_SETUP.md). The custom-image prototype is
withdrawn from release consideration after card read-back verification failed.
It is not a public download. The normal software installer is the supported
direction; it does not replace or rebuild Raspberry Pi OS.

## Existing 64-bit Raspberry Pi OS

Start with an already booted Raspberry Pi OS Lite (64-bit), with your own SSH
login and internet connection. Extract the Pi installer archive and run:

```sh
cd PedalBridge
sudo ./pi/install.sh
```

`SUDO_USER` chooses your existing administrator. For a root shell, explicitly set
`PEDALBRIDGE_ADMIN` to your existing login. The installer adds the bridge service,
USB HID access, Bluetooth discovery/streams, Wi-Fi fallback watcher and optional
troubleshooting dashboard. It preserves current login, SSH keys, boot settings,
firmware, partitions and connected Wi-Fi/Ethernet. It never copies accounts from
the build machine or signs into Codex. A new hotspot identity/password is generated
on the Pi if none exists; existing PedalBridge hotspot settings are retained.
The dashboard is off by default and can be enabled from the tablet settings.

After install, connect Stadium and/or Quad Cortex by USB and choose the helper in
the corresponding app. Configure home Wi-Fi in the app's PedalBridge tab. The
fallback hotspot is used when no client Wi-Fi is available. SSH still uses your
Pi OS credentials. To inspect generated hotspot settings locally, use `sudo nmcli
--show-secrets connection show pedalbridge-ap`; do not post that output publicly.

This installer targets Raspberry Pi OS with NetworkManager and `wlan0`; it is
not a pre-imaged SD card and does not require or perform disk flashing. Use the
official supply and healthy storage. Codex installation/authentication is optional
and separate, using your own OpenAI account.

## Build from public source

See `scripts/build_mac.sh` for Mac. Create `work/venv`, install `requirements.txt`
and `pyinstaller`, then run the script with `CODE_SIGN_IDENTITY` set to your own
identity (or `-` for a local ad-hoc build). Installer archives are generated from a
reviewed source allowlist by `scripts/package_installers.py`.
