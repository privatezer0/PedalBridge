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
NetworkManager/AP guidance informs the portable-device plan. Quad Cortex support
is deferred and no Neural DSP software/assets are included in this release.
