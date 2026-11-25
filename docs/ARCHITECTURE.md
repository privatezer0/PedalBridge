# Architecture and handoff

Tablet StadiumPad → pinned TLS → PedalBridge → Stadium editor TCP + USB MIDI.

The helper owns a fixed operator-configured target. Clients cannot choose upstream
hosts or ports. Protocol v1 begins each TLS connection with one bounded JSON line:
`protocol`, private `token`, and `channel` (`status`, `updates`, `commands`, `matrix`).
Status is read-only and does not own an editor lease. Stream connections also send
one shared random `session`, the expected hashed native `device` identity, and the
expected target `generation`. An `{ok:true}` JSON line precedes unchanged ZMTP
bytes. Stream identity/preset/transaction validation remains in StadiumPad.

A lease requires the same session on both streams. Duplicate channels or a second
session are refused. Either stream closing closes the pair. Target/USB/route
changes revoke the lease; inactivity is bounded. Backpressure bounds forwarded
chunks. No raw frames, tokens, URLs, device serials or owner data are logged.

Matrix is an authenticated control request tied to the active editor lease. It
accepts only typed `strip`, `clearSolos`, or `panel` commands, verifies the actual
current Stadium MIDI properties, fresh USB identity and generation, then sends
bounded CC packets. It never accepts arbitrary MIDI words. Native CoreMIDI broker
stays alive rather than reopening the client for every fader update. ALSA adapter
has a separate physical USB serial check. Audio/MIDI interface settings are not
changed. Existing StadiumPad Matrix readback/gesture coalescing remains in place;
a MIDI send acknowledgment alone is not evidence the pedal applied a value.

The USB network serial is not the same string as native product serial. Verified
identity binding uses USB I/O registry/sysfs ancestry → network interface → native
ProductInfo read, plus that physical USB serial → CoreMIDI/ALSA MIDI endpoint.
Only existing DHCP/neighbor entries on a physically identified Stadium USB network
are checked; there is no LAN subnet scan or configuration mutation.

Local state: macOS Application Support/PedalBridge; Linux XDG state/pedalbridge.
Certificate/key/token/status are private local files. macOS client pairing goes to
Keychain; Android pairing uses app-only AES-GCM Keystore encryption. A local process
lock prevents duplicate servers for one state directory. Reset pairing rotates the
token while retaining the pinned certificate; stop first so old streams are closed.
Bonjour advertises version only, never pairing credentials. No HTTP admin endpoint
or unauthenticated MIDI service exists.

Current code entry points: `pedalbridge/server.py`, `stadium.py`, `discovery.py`,
`midi.py`, `security.py`; native `mac/App.swift`, `mac/MIDI.swift`. StadiumPad changes
live in its separate repository: PedalBridgePair/Connection, WireSocket, monitor,
connection UI, Matrix callbacks and Android equivalent. The separate existing file
companion is not integrated into this first helper release.

Next: qualify actual Matrix write/readback/restoration with owner authorization;
physical Android pairing/layout and USB mode; Pi OS/ALSA/network-interface naming;
headless first-boot AP/pairing reset/provisioning; daemon lifecycle and signed update
packaging. Quad Cortex adapter remains explicitly deferred. No firmware update,
preset migration or broad USB takeover is part of this milestone.
