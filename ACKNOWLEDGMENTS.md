# Acknowledgments

Line 6 built Helix Stadium, its editor, Matrix mixer and documented MIDI controls.
PedalBridge builds on that work to make tablet use convenient; it is not intended
to diminish Line 6's work or impersonate an official product.

The [StadiumPad](https://github.com/privatezer0/StadiumPad) project supplies the
existing protocol, guarded client transactions and Matrix behavior used by clients.
Protocol research was informed by [Vheissu/helix-stadium-tools](https://github.com/Vheissu/helix-stadium-tools), credited in StadiumPad with its retained MIT notices.
PedalBridge's small read-only probe follows those observed OSC/MessagePack formats;
it does not bundle vendor editor binaries, private file credentials or catalogs.

Libraries: Python, cryptography, pyzmq/libzmq, msgpack, python-zeroconf and
python-rtmidi. Their licenses remain applicable. The packaged Mac app includes
third-party notices gathered from the installed distributions, plus Python runtime
notices. SwiftUI, Network and CoreMIDI are Apple frameworks. Raspberry Pi's official
NetworkManager/AP guidance informs the portable-device plan. No proprietary Neural DSP software/assets are included.

## Quad Cortex / QCPad

Neural DSP developed Quad Cortex and Cortex Control. Thank you for their hardware,
sound design and desktop editor; this independent tablet tool is not an official
product or an attempt to diminish that work. No Neural DSP binaries or artwork
are bundled.

[Stokes' pyquadcortex](https://github.com/stokes-audio/pyquadcortex) supplies the
MIT-licensed USB HID/protobuf protocol engine. Exact upstream revision and license
are retained under `third_party/UPSTREAM.md` and `third_party/pyquadcortex/LICENSE`.
The serialized backend/view model were adapted from our [QCPad](https://github.com/privatezer0/QCPad)
source at4c20b28, with bridge-specific identity/context/backup guards added here.
Local CorOS4.1.1 connection uses the upstream4.1 EXPERIMENTAL profile; it does not
change upstream qualification claims. hidapi, protobuf and typing-extensions
licenses are included with the packaged helper too.

## Pi appliance

Raspberry Pi OS / Debian provide the base system; Cockpit provides authenticated
web administration and terminal; NetworkManager provides hotspot/client networking;
OpenAI provides the official Codex CLI (Apache-2.0, licence in pi/CODEX-LICENSE).
Upstream packages retain their own licences; no affiliation/endorsement is implied.


Bluetooth transport uses Apple's Core Bluetooth/Compression frameworks, Android's
Bluetooth LE APIs, Linux/BlueZ and dbus-next. Raw-DEFLATE interoperability follows
Apple's published COMPRESSION_ZLIB format and Python/Android zlib APIs. Existing
Line 6/Neural DSP and prior independent developer credits above remain applicable.
