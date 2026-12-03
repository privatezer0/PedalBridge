## Owner Matrix performance override — 2026-12-02

For the visible Matrix mixer, validate the USB device, editor lease and MIDI
routing once on stream opening. Keep the MIDI connection open while the mixer
is visible and close it on dismissal. Do not add state/settings reads or wait
for pedal readback around each fader/pan/toggle message. Subscription feedback
runs separately. Preserve typed bounds, disconnect/target invalidation and no
replay. This owner direction supersedes earlier per-message Matrix readback and
fresh enumeration requirements; preset/tone/save safeguards remain applicable.

# PedalBridge

Read README.md and docs/ARCHITECTURE.md. This is the owner's explicitly requested tablet-to-helper-to-pedal architecture. Stadium and Quad Cortex adapters now coexist. Keep builds and private settings on external Alian. Do not alter studio audio routing, default devices, input gain, pedal firmware, presets or unsaved edits.

Transport preserves StadiumPad's typed commands, serialized transactions, backups and readback. Never retry uncertain writes. Hardware write qualification requires explicit authorization and a newly verified spare. Pairing uses TLS certificate pinning and a private random token. Never log pairing tokens, raw payloads, device serials or preset data; never commit them. Only a single tablet editor lease owns a target at a time. Target/USB identity changes terminate the lease instead of silently rerouting commands. Matrix requires a matching physical USB MIDI Stadium; Wi-Fi alone must report it unavailable. No generic MIDI sender or client-chosen proxy destinations.

Pi image/AP source and ARM64 VM tests are implemented; actual Pi hardware qualification remains pending. Never change this Mac's network or Wi-Fi settings to test AP mode. No claim of Linux/Pi hardware validation from Mac tests. Preserve source credits. Commit related source/tests/docs and push after completed features/builds; no force pushes or binaries in Git.

The Mac app starts the saved Stadium connection once per app launch. A deliberately stopped bridge must stay stopped when its window reappears. First launch may auto-connect only a unique discovery result; do not guess between multiple pedals. Never replay commands after a reconnection.

Quad Cortex0.2 uses one unique physical QC HID interface and native firmware/identity
gate. Authenticated qcstatus is read-only; qc is a separate single editor lease with
bounded typed request IDs. Preserve source credits/native backups/context/readback.
Only explicit owner-authorized spare tests may write QC presets. Scoped owner-authorized new-spare move/parameter/restoration checks passed; see
docs/VALIDATION.md. No full editor parity or Pi hardware claim. Never restore
the old public HTTP service or embed arbitrary USB/network destinations.

Pi appliance0.3.1 keeps root within the verified8GiB image. Do not reintroduce
unattended root growth: the initial physical0.3.0 boot recorded ext4 bitmap/
directory errors after expansion. Underlying media/power cause remains unproven.
Enable NM/Wi-Fi in offline image settings, not only firstboot. Builder must apply
image_settings to both marked root and actual FAT boot volume. Boot reports must
never contain credentials/SSID/passwords/tokens/serials. Home-client failures
restore AP with bounded activation; actual Pi radio qualification is still required.


Live Pi owner setup (2026-11-26): the owner's manually imaged stock OS boots and
SSH works. Preserve it; do not resume image/card troubleshooting or run the offline
install-root.sh on it. Actual AP activation/owner visibility, bridge startup,
passwordless owner dashboard and terminal checks passed. Actual pedal USB and
reboot persistence still require qualification. Explicit owner-only web mode is
pi/enable-local-web.sh; keep its private-link firewall and user-session boundary.
Codex login uses official device authorization as the owner; never commit auth
state. The temporary isolated Mac DHCP listener must remain until owner stops it.


CURRENT Pi blocker (2026-11-26): after successful home-Wi-Fi join, Codex tool test
and reboot auto-rejoin, ext4 reported damaged metadata/bitmap checksums. Codex
and some Cockpit drop-ins are unreadable. Owner still awaits official PSU; stop
Pi writes/repairs until stable power. Historical undervoltage recorded; cause is
unproven. Eight critical configuration/auth/identity files backed up privately
on Mac. Do not claim full readiness, run fsck mounted, or repeat image flashes.


Owner Bluetooth appliance direction (2026-11-26) supersedes manual pairing/link and
always-on dashboard instructions. StadiumPad is first; QCPad Bluetooth is deferred.
Choose Mac/Pi inside each app over BLE, with no login/code/link. Keep separate saved
helpers per app. USB first independent of home Wi-Fi; only unique verified targets.
Pi Wi-Fi settings and worker restart live in a dedicated PedalBridge tab. Web off at
boot and optional for troubleshooting; preserve SSH and isolated Mac DHCP. No silent
LAN fallback for a Bluetooth helper session, no uncertain-write replay. Bluetooth
radio performance must be measured on actual hardware; do not claim lower latency
or Android/Mac qualification from successful iPad/Pi reads.


Current owner direction (2026-11-26) adds explicit Hybrid and Full PedalBridge modes.
Hybrid permits direct tablet/Stadium Wi-Fi only after native identity matches the
selected helper; Matrix uses an exclusive USB-verified `matrix-session` lease.
When direct Wi-Fi is unavailable, reconnect read-only into Full PedalBridge; never
resend uncertain edits. Full mode is forceable even with good Wi-Fi. Remember helper
and mode; no settings popup on normal launch. QCPad Bluetooth remains deferred.
The Pi has now booted on its official PSU (throttled=0x0); existing SD bitmap checksum
damage persists. Do not run mounted fsck or reflash it. Isolated Mac DHCP stays up.

Current QCPad direction (2026-11-26) supersedes the earlier Bluetooth deferral.
QCPad0.4 supports the same BLE appliance channels, with an independent saved helper
and QC lease, alongside an experimental native iPad USB route. Actual Pi QC HID
Version/live-grid and actual iPad BLE reads/reconnect are qualified; tone/save writes
were not exercised on this route in that session. Linux interface5 metadata0/0
requires exact sysfs ancestry and measured descriptor hash, then a matching hidraw
endpoint. Do not revert to the openable-but-silent libusb session or broaden raw
USB/audio permissions. Optional compactState suppresses only identical idle snapshots;
legacy clients keep full replies. Direct iPad DriverKit testing is separate.

Owner-authorized QC feature work (2026-11-27): implement the non-cloud QCPad parity backlog through typed helper actions, starting with undo/parameter controls, scene/expression, routing and Global EQ. Newly verified spare tests and restoration are authorized; preserve saved owner presets, snapshot/restore global settings, retain exact device/context/readback/no-replay guards. Cortex Cloud/account integration is excluded. The owner requests unattended work; do not introduce broad raw native commands or publish private contact/auth/device data.

## Preserve the iOS clients — owner instruction, 2026-11-29

Mac/Android work must retain compatibility with the tested full iOS clients. Keep
helper build outputs isolated from app outputs, preserve existing typed request and
response shapes, and do not require an iOS feature removal or settings reset. For
shared protocol/engine changes, run helper tests plus the affected iOS client's
regression suites and actual spare-preset route checks before claiming delivery.
Keep the prior validated helper available outside the owner delivery folders until
its replacement is qualified. Do not install a reduced iOS app to accommodate the
helper or silently replay edits after reconnecting.
