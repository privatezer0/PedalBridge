## Matrix performance update — 1.0.1 (December 2, 2026)

StadiumPad's mixer now uses a persistent typed `matrix-control` stream for the
lifetime of its window. Device/lease/generation and MIDI routes are established
at opening. The Pi opens its ALSA MIDI output once and sends subsequent fader,
pan, mute, solo and panel commands directly. There are no native settings reads,
USB enumeration, port opens, or per-message acknowledgement round trips on this
Linux send path. Closing the window closes the stream and MIDI port; the Hybrid
editor lease remains separate. A lost lease/target, malformed command or failed
send stops the stream. Nothing is replayed. Existing clients retain their legacy
`matrix` request behavior and QCPad is unchanged.

This follows the owner's explicit December 2 direction: validate communication
once, send MIDI immediately while the mixer is open, and close it on dismissal.
Changing MIDI assignments while open requires reopening the mixer. Live feedback
is asynchronous, not a prerequisite for the next send. Stream/adapter tests and
an actual Swift-client/TLS-helper synthetic burst/close/reopen check passed;
physical iPad/Pi audible timing is not established by these tests.

## Official Mac editor priority —0.5.1

Mac PedalBridge yields only the affected pedal while Helix Stadium or Cortex Control
is running locally. Stadium streams/Matrix leases close on target-generation change;
QC native session closes and queued writes reject. Independent other-pedal access
remains available. No app is killed, no audio/settings modified. Process inspection
uses executable paths only. Pi cannot identify an official editor on another host;
clients explain unexpected failures conditionally and require manual reconnect.

## QC occupied moves — 2026-11-27

Same-row swaps use one native mixed-drop GridMove frame (dragged=True,
displaced=False), confirmed against both endpoint signatures, the full model-data
multiset and expected stomp assignments. This supports full rows without scratch
cells or effect recreation. Cross-row exchanges retain the qualified temporary-cell
sequence; both full different rows reject before any write. Never substitute two
True drops or replay an unconfirmed exchange. See docs/VALIDATION.md for actual
CorOS4.1.1/iPad/Pi qualification and the separately gated physical spare test.

## Hybrid and Full PedalBridge — 0.4.1

Full PedalBridge retains the existing single editor lease with commands/updates.
Hybrid uses direct Stadium Wi-Fi for those streams after matching the native device
hash to the chosen helper. The `matrix-session` channel reserves the same exclusive
helper lease without opening another native editor connection. Its fixed zero-byte
heartbeat keeps it alive; EOF, a target-generation change or helper restart revokes
it. Only bounded typed `matrix` requests are permitted, with fresh physical USB,
MIDI channel, device/generation and lease checks before sending. Native streams
cannot be attached to a Matrix-only lease. Closing either route never replays edits.

Pi's BLE listener explicitly requests BT_SECURITY_LOW to match the Mac peripheral's
`withEncryption:false`. `pi/configure-bluetooth.py` sets BlueZ
`ReverseServiceDiscovery=false`: this appliance is the GATT peripheral, not a client
of the tablet's protected services. WirePlumber's `monitor.bluez-midi` is disabled
on this dedicated Pi; USB ALSA/MIDI remains available. See the upstream
[BlueZ 5.82 configuration](https://github.com/bluez/bluez/blob/5.82/src/main.conf)
and [L2CAP socket options](https://github.com/bluez/bluez/blob/5.82/doc/l2cap.rst).
These changes are Pi-only and do not change the studio Mac's audio configuration.

# Architecture and handoff

Current private appliance: tablet → BLE → Mac/Pi PedalBridge → Stadium USB or Wi-Fi.
The older pinned-TLS LAN listener remains for existing clients/local relay plumbing.
Normal StadiumPad helper selection uses Bluetooth only, without a manual credential
workflow. Automatic private trust is an explicit owner instruction (2026-11-26).

Bluetooth metadata protocol2 advertises PSM/public certificate fingerprint/name.
The fixed service UUID ends in 2ad1, information characteristic differs in the first
UUID word (7001). A single credit-based L2CAP connection carries frames with big
endian kind:u8, channel:u32, size:u32. Kind1 opens a logical local relay socket;
kind2 carries opaque bytes, kind3 closes that stream, kind4 carries a u32 expanded
size followed by raw DEFLATE. Payload/expanded limit16 KiB, twelve channels maximum,
per-stream receive queues bounded4 MiB. Closing the physical link closes every
logical socket and its editor lease. No editor command is retried or replayed.

Pi implements the peripheral with BlueZ D-Bus GATT/advertising and a fixed Linux
LE CoC listener. Mac uses CBPeripheralManager. Each logical socket reaches only the
fixed local pinned-TLS listener. Pair/channel/status requests retain internal
identity tokens, device/generation checks and single-editor ownership; no token is
advertised. The owner requested no user authentication/pairing ceremony; BLE link
encryption is not required and no radio-encryption claim is made.

The typed settings channel reports helper/pedal status. Pi-only root helper accepts
fixed stdin JSON actions for NM profile management and web control; it cannot run
arbitrary commands. Passwords are absent from arguments/logs. The existing named
Wi-Fi profile retains UUID, has root-only permissions and rolls back on activation
failure. Network operations share the existing recovery lock. Restart acknowledges
then drains/closes native adapters and execs a fresh worker; the OS is not rebooted.
Mac has no Pi network settings. There is no settings command to write pedal tones.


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

## Quad Cortex adapter — protocol1 extension,0.2.0

The same TLS port/token/pin accepts `qcstatus` (read-only, no lease) or `qc`
(device/generation-bound persistent editor lease). QC is independent of Stadium's
SUB/DEALER lease. After QC handshake, each bounded JSON line has increasing integer
`id`, typed `action` (`state`, `catalog`, `captures`, `command`) and a `body`.
Responses match the ID, have `ok` and sanitized `result`/error. Input64KiB, reply4MiB,
idle30seconds, one QC owner. No raw HID, arbitrary hosts, files or MIDI packets.

`quad_cortex.py` binds upstream HID open to exactly one VID152A/PID880A/interface5
usage1/0 device. Connection identity comes from native QC serial (hashed); physical
path/USB identity is re-enumerated beside writes. Every reconnect changes generation.
CorOS4.1.1 uses upstream4.1 EXPERIMENTAL support, other firmware blocked.
`qc_engine` is the QCPad serialized backend/model port; vendored upstream revision
and MIT notices retained. Before a write, refresh native state, compare
preset/scene/model/parameter context, save private native preset bytes, then perform
the typed operation with native readback. Failed operations never automatically
retry; explicit Refresh is required. Scoped owner-authorized spare move/parameter/restoration qualification passes; see VALIDATION.md.

The Mac starts QC even without a configured Stadium. QC backups are separate under
Application Support/PedalBridge, owner-only permissions; never published. Tuner/tap
are restricted native CoreMIDI commands to one online QC USBVendorProduct endpoint
with fresh physical HID and actual MIDI channel checks. Linux performance MIDI and
Pi/AP remain unqualified; no arbitrary fallback endpoint is used.

## Sync and move integrity — 0.2.1

One fresh preflight is reused under the same lock. The open HID handle is immutable,
serial-verified at connect and generation-guarded; physical identity is checked
beside writes. Removing redundant Version/preflight reads reduces overhead without
replaying writes. Move confirmation uses logical sparse grid addresses and compares
all model data, preserving unknown fields. Dynamic combo values compare selected
label plus metadata because QC rescales their numeric encoding when lists change.
Only one move is sent; bounded subsequent reads await confirmation.

Raw research tracing is disabled normally. A local owner-only state marker
`qc-ui-trace.enabled` enables bounded private capture for an explicit investigation;
remove it when finished. Never publish traces. Normal state listeners still process
mode/scene/grid events without collecting raw payloads. Mac quit waits for child
exit with a bounded watchdog targeting only its own process.

### Local Mac USB ownership

QCPad's direct worker holds a per-user advisory flock at the standard QCPad Mac
application-support path. Mac PedalBridge checks whether it is actually held and
yields QC only. USB detection and bridge mode do not claim it. A second direct
worker fails clearly; crashes release the lock. This is local process cooperation,
not a network API or authentication mechanism. All native identity/context and
no-replay guards remain in place.
