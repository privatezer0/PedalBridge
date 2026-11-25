# PedalBridge

![PedalBridge](assets/brand/pedalbridge-logo.svg)

Keep your tablet wireless while your pedal stays connected to a Mac or Raspberry Pi.
PedalBridge is a local, paired transport for **StadiumPad**. Quad Cortex support is
planned separately; this release does not control Quad Cortex.

## First Mac milestone — 0.1.0

- Native Mac app with Stadium discovery, USB / Wi-Fi / Automatic route selection,
  live connection and Matrix availability, and private QR/link pairing.
- Encrypted, certificate-pinned tablet connection. Pair once in StadiumPad's
  **PedalBridge** connection mode on iPad or Android.
- Stadium's existing editor streams pass through unchanged, retaining StadiumPad's
  typed operations, native backup/readback and no-uncertain-write-retry behavior.
- A single tablet editor owns the helper's pedal connection at a time. Disconnect
  that tablet before using another. A lost stream or changed target closes the lease.
- Matrix MIDI uses the Stadium connected physically to the helper. Its USB network
  identity and USB MIDI serial are checked against the same physical device. A
  matching name alone is insufficient. USB loss disables Matrix.
- No cloud account, audio capture/routing, system input gain change, firmware update
  or automatic preset edit/save. Existing clone-file companion remains separate.

The USB network and MIDI serials use different representations; the helper verifies
both through the physical USB network interface instead of assuming their hashes
are equal. In Automatic mode, choose the Stadium's Wi-Fi address as the configured
fallback; the helper prefers its verified USB peer when present. A route change
closes the old tablet session: reconnect rather than replay an uncertain command.
Forced USB never falls back to Wi-Fi. A Wi-Fi-only pedal connection supports the
editor but has no Matrix MIDI capability.

### Use it

1. Run PedalBridge on your Mac, enable Stadium Remote Access, and choose your Stadium.
2. Connect Stadium to the **Mac** by USB for Matrix control; your tablet needs no pedal cable.
3. Click Start Bridge. In updated StadiumPad choose PedalBridge and scan the private
   QR code with the tablet camera, or paste its pairing link.
4. Connect. You can charge the tablet separately or use it unplugged.

Leave the helper running. To revoke old tablet access, stop the bridge, click
Reset Tablet Pairing, restart and pair your tablets again. Treat the QR/link as a
private credential. Do not post it or expose the listener through port forwarding.

## Validation status

Implemented and tested on the studio Mac: signed standalone app, real Stadium
USB network discovery and identity, USB MIDI identity binding, ten relay/auth/lease
and Matrix-mapping tests, and repeated read-only native Swift sessions through TLS.
Android's native client in an isolated tablet emulator read the real Stadium and
its three Matrix outputs through the helper. The physical iPad Pro read the real
preset/live events through the Mac app and reports its Matrix popup ready while
local Stadium USB MIDI is absent. No presets or mixer levels were changed for these
checks. **Actual bridged Matrix writes/restoration and Android physical tablets
remain to be qualified.** Android retains its existing editor feature coverage;
it does not yet have the iPad's complete Matrix/Global EQ/Command Center UI.

## Raspberry Pi roadmap

See [architecture](docs/ARCHITECTURE.md) and [headless/AP plan](docs/RASPBERRY_PI.md).
The portable Python core and ALSA USB MIDI adapter are implemented but **not tested
on Pi hardware**. AP setup is a plan, not a tested image or an active Mac hotspot.

## Develop

Python 3.11+; macOS 14+ for the Mac app. Work and builds belong on an external drive.

```sh
python3 -m venv work/venv
work/venv/bin/pip install -r requirements.txt
swiftc mac/MIDI.swift -o work/pedalbridge-midi
work/venv/bin/python -m unittest discover -s tests -v
work/venv/bin/python -m pedalbridge --discover
# Choose a discovered address; secrets remain in this private state directory.
work/venv/bin/python -m pedalbridge --stadium-host YOUR_STADIUM_HOST --route automatic --midi-helper "$PWD/work/pedalbridge-midi"
work/venv/bin/pip install pyinstaller
CODE_SIGN_IDENTITY='Apple Development' scripts/build_mac.sh
```

Source credits: [Acknowledgments](ACKNOWLEDGMENTS.md). This independent tool is not
an official Line 6/Neural DSP product and is not endorsed by either company.

### Automatic Stadium connection

Opening the Mac app automatically starts the bridge with the last saved Stadium address and connection route. If no Stadium has been saved, the app searches and connects when exactly one result is found; multiple results require choosing a pedal. Reopening the window does not override a deliberate Stop Bridge. If the saved pedal is offline, the running helper waits and retries its connection health checks without replaying commands.
