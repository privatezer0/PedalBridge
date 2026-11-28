# Install PedalBridge

No installer contains a developer account, Wi-Fi credentials, pairing identity,
SSH host key, tablet token or Codex login. Each installation creates its own state.

## Mac (Apple silicon, macOS 14 or later)

Unzip the Mac download, drag **PedalBridge.app** into Applications, and open it.
The current personal build is development-signed, not notarized; macOS may ask
for Open confirmation and Bluetooth/Local Network permission. Connect the pedal
by USB. Stadium may also use its own Wi-Fi; Matrix requires USB. Quad Cortex
requires USB. Select this helper in the tablet app. It starts when opened and
remembers its own settings. Quit another editor/helper using the same USB pedal.

## Raspberry Pi 5 / 64-bit Raspberry Pi OS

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
