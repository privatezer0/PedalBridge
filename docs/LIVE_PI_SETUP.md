# Install on a working Raspberry Pi

Start with the owner's successfully booted stock Raspberry Pi OS and verified
SSH login. Keep that login and Ethernet connection available while enabling the
hotspot and installing the application. `pi/install-live.sh` is separate from
the offline image builder: it preserves the current account/password, SSH host
keys, machine-id, hostname, cloud-init, boot configuration, firmware and partitions.

The installer accepts an existing administrator name, a source archive, private
hotspot JSON (`ssid`, `wifiPassword`), a PySocks wheel for optional download
proxying, and the pinned official ARM64 Codex archive. Do not commit credentials
or these per-unit configured artifacts. Pass `PEDALBRIDGE_DOWNLOAD_PROXY` only
for the installation session; no proxy is stored in service configuration.
An SSH reverse SOCKS listener on the Pi loopback interface can provide package
downloads over the direct Mac link without Internet Sharing or Mac route changes.

The application runs as a dedicated unprivileged `pedalbridge` service account.
The existing administrator gets only the fixed dashboard helper in its dedicated
sudo rule. By default, authentication for Cockpit and its terminal uses the existing account.
Pairing remains certificate-pinned and private; the web page masks the link.
Existing bridge settings, native backups and pairing identity survive reinstall.

The wireless profile uses NetworkManager AP mode, WPA2/RSN, US channel6 and a
shared IPv4 network at10.77.0.1/24. It touches only the named wireless profile;
Ethernet remains available. Wi-Fi client mode can replace the AP, with bounded
failure fallback to the AP through the existing dashboard actions.

Validate on actual hardware before claiming readiness: Wi-Fi AP state/IP/DHCP,
authenticated dashboard and terminal, bridge startup/discovery and reboot
persistence. No pedal settings or presets should be changed during installation.
Actual Stadium/QC USB operations still require their own hardware qualification.

Regression tests exercise the configuration against a temporary OS tree and
verify that identity/login/boot files and existing bridge settings survive, and
that invalid credentials/account input causes no writes. A live service unit
starts after NetworkManager/Avahi rather than depending on image-firstboot work.

## Optional private-network owner console

The owner explicitly requested a web console without a separate password. On an
already installed Pi, run `sudo bash pi/enable-local-web.sh jason` to enable this
opt-in mode. Cockpit launches a local session as the named existing user; its
terminal is not root. HTTPS and tablet certificate pinning/pairing tokens remain
in place. SSH authentication is unchanged.

The console is reachable by devices on the private Ethernet/Wi-Fi links. A scoped
nftables table restricts TCP 9090 to loopback and private/link-local addresses on
eth0/wlan0; it does not flush other firewall rules or change SSH/bridge ports.
Cockpit requires this access guard before startup. Keep this owner appliance on
a trusted network: anyone on those permitted links can use the owner's console.
This mode is not enabled by the default installer.

Physical Pi 5 checks completed on the owner's manually imaged OS: AP active at
10.77.0.1 and visible to the owner, PedalBridge listening, HTTPS dashboard opened
in a fresh browser without cookies/password, and a real terminal PTY ran as the
owner. An isolated test interface could reach SSH but could not reach the web
console. Existing identity/login/boot-file hashes were unchanged; all 42 Python
regression tests passed on the Pi. Reboot persistence and actual tablet/pedal
operations remain separate checks.

## Codex on the headless Pi

The pinned official ARM64 Codex CLI is installed as `/usr/local/bin/codex`.
The full official package also supplies its code-mode and execution hosts;
`pi/install_codex.py` verifies the pinned package checksum before installing it.
Account state is preserved. A read-only Codex terminal command was verified on
the live Pi using its direct home Internet connection, without a Mac proxy.
Run it as the existing owner, not root. The editable project lives at
`~/Projects/PedalBridge`; the daemon runs a separate copy under `/opt/pedalbridge`.

Use `codex login --device-auth`, complete the official account authorization in a
browser, then verify `codex login status`. Authentication stays in the owner's
private Codex state; never commit or share that state or copy desktop credentials
into the project. The initial configuration uses workspace-write sandboxing and
on-request approvals. Codex requires Internet access; offline pedal control does
not. During direct Mac Ethernet setup an ephemeral loopback HTTP CONNECT proxy
can carry authentication over SSH without changing the Mac's default route.
No temporary proxy is written into the runtime service or shell profile.

Official authentication guide: https://learn.chatgpt.com/docs/auth

## Home Wi-Fi with portable fallback

Save a home network using the dashboard's Network section. Its credentials stay
in the root-only NetworkManager profile, never process arguments or logs. Home
Wi-Fi has higher autoconnect priority than the portable AP and one automatic
activation retry. At every boot `pedalbridge-network-boot.service` explicitly
tries the saved client profile with a 30-second limit, then restores the AP if
joining fails. No Internet probe is used to decide whether to keep a working
home connection; an ISP outage should not disconnect local tablet control.

A 15-second watchdog recovers a disconnected wlan0, using the same bounded
home-then-hotspot switch. Once AP mode is active it stays active, avoiding
repeated disconnections for tablets at a venue. To return to home mode, reboot
or select Join Wi-Fi in the dashboard. A single Wi-Fi radio runs either home
client mode or its hotspot; both are not advertised simultaneously. The home
network supplies Internet for Codex; the portable AP alone does not.

At home use `https://pedalbridge.local:9090/pedalbridge` and
`ssh jason@pedalbridge.local`; on the hotspot use `10.77.0.1`. Discovery advertises
actual interface addresses; tablets may need to rediscover/reconnect after the
address changes. Networking operations share a lock and do not restart or modify
pedal presets, mixer settings, SSH identity or studio Mac networking.

### Physical validation and current storage blocker — November 26, 2026

The first join with a nonmatching SSID restored the hotspot. Joining the correct
home SSID obtained DHCP/DNS/Internet; a Codex response and read-only terminal tool
command succeeded without any proxy. The Pi then rebooted and automatically
rejoined home Wi-Fi; bridge and watchdog were active, boot recovery exited 0 and
a direct HTTPS Internet check returned 200.

That same reboot exposed ext4 metadata/bitmap-checksum errors affecting the new
Codex directory and some web-console systemd drop-ins. Codex currently cannot
launch from that directory; the full setup is not ready for standalone delivery.
The firmware reports a historical low-voltage event, but the exact cause of the
filesystem damage is not established. The owner is still waiting for the official
power supply. Further Pi installs/repairs are paused until power is stable. Do
not run fsck against the mounted root filesystem or repeat card flashes.

A protected backup on the Mac contains readable home/AP profiles, Codex account
state and bridge pairing identity (all eight critical files present and readable).
The wider backup returned errors, so do not claim every OS file was preserved.
Credentials, backup archives and diagnostic logs must stay out of Git. Recheck
and repair offline only after stable power, then revalidate console, Codex and
both networking modes. Source tests pass (47); that does not certify storage.

## Copy a tablet pairing link

In the web dashboard's Bridge section, press **Copy pairing link**, then paste
into StadiumPad's PedalBridge connection screen (the same link also pairs QCPad).
The field can remain masked while copying. If a browser blocks clipboard access,
the console first tries its selection-based copy path; if that is also blocked,
it reveals and selects the link for the browser's native Copy action. Regular
status refreshes preserve an unchanged selection. Keep this link private.

Browser regression checks cover real Clipboard API and legacy copy, blocked
clipboard/manual selection, selection surviving refresh, and an empty-link button
at desktop/tablet widths. Run `tests/cockpit-copy.cjs` with an installed Playwright
module; `PLAYWRIGHT_MODULE` and `CHROME_PATH` optionally select existing tooling.

## Wi-Fi editor health and temporary console recovery — November 26, 2026

USB MIDI discovery is optional. An ALSA failure must disable Matrix rather than
mark a separately verified Stadium Wi-Fi editor unavailable. Linux now avoids
opening an ALSA client when no unique physical Stadium USB device exists, and
closes discovery ports. Tests inject repeated MIDI failures and verify healthy
Wi-Fi identity/generation remain stable with Matrix false.

After deploying the fix, eight live samples across48seconds retained both Stadium
and tablet editor connections, with Matrix false and no health errors. The physical
iPad independently reported connected,20 blocks and incoming events. This verifies
read-only connectivity; it is not a long-duration guarantee or a preset write test.

The earlier filesystem damage made persistent Cockpit drop-in directories
unreadable and allowed the login screen to return. `enable-local-web.sh jason
--runtime` restores the requested owner session and the same private-link firewall
using `/run` files. A fresh browser without cookies/password verified dashboard,
helper status and real user PTY after this recovery. Runtime restoration lasts
until reboot only: durable repair still awaits stable power/offline filesystem
repair. No broad firewall flush, account password change or pedal write occurred.

## Wi-Fi latency and disconnect diagnostics — November 26, 2026

The saved home Wi-Fi profile now disables client power saving (`powersave=2`).
The live Pi had power saving on and a strong signal; baseline identity reads were
208/191/205/1225ms. After disabling it, eight reads were171–316ms with no failures.
These are small read probes, not preset-switch measurements; safe preset changes
still include backup, identity and readback operations, which are retained.

While a verified Wi-Fi editor lease owns live TCP streams, the helper no longer
opens a competing native identity client every second. It still checks optional
USB arrival and performs full identity/route checks before switching to USB.
Lost streams revoke the lease, idle leases stay bounded, and no writes replay.
When no lease is active, normal identity discovery/health probing continues.

Private status now records only sanitized disconnect categories/counters and
health-failure counts, without tokens, frames or preset content. This distinguishes
pedal stream closure, tablet closure, idle expiration and target changes.52 Python
tests pass. Ten live samples across50sec kept Stadium connected; the editor was
connected in9/10 (initial sample preceded app connection), with zero health failures
and no recorded disconnect. This does not prove the reported3sec preset delay is
fully eliminated or fix the separate filesystem/power blocker.

## Small native TCP latency hint — November26,2026

Linux native-pedal sockets request TCP_QUICKACK when connected and after receiving
reply chunks. This prompts acknowledgments for fragmented native replies; the
hint is reapplied because it is not permanent. Existing TCP_NODELAY stays enabled.
Only an optional socket hint changes: opaque bytes, editor leases, request order,
backups and write/readback rules remain intact. Unsupported/closing sockets ignore
the hint. No global sysctl, Wi-Fi mode or protocol change is required.

See the Linux TCP manual: https://man7.org/linux/man-pages/man7/tcp.7.html

54 Python tests pass, including socket-hint handling and existing TLS/opaque-stream
checks. The deployed Pi plus physical iPad read-only benchmark changed a complete
sequential state read from897ms to707ms (~21%). A subsequent grouped-read client
optimization is documented in StadiumPad; do not attribute its additional gain to
this transport hint. Actual preset/model/move action latency is not measured by
this read-only check. The separate persistent storage/PSU blocker remains.

## Physical Stadium USB qualification — November26,2026

The owner's Stadium was connected to the Pi by USB. USB network and MIDI identity
binding succeeded; Automatic selected USB and advertised Matrix available. The
first minute exposed a real resource fault: periodic RtMidiOut inspections left
native ALSA clients pending garbage collection; client count grew to68 (62RtMidi),
then ALSA allocation failed and the old route logic fell back to Wi-Fi.

Linux inspection/send now explicitly delete their native MIDI clients in finally
blocks, including failed sends. The documented method releases the C++ client
immediately: https://spotlightkid.github.io/python-rtmidi/rtmidi.html#rtmidi.MidiOut.delete
USB editor selection is now independent of MIDI availability: verified physical
USB networking remains preferred if MIDI fails, while Matrix is unavailable until
its matching MIDI endpoint is online. No native command or MIDI send was tested
against the real pedal; all hardware operations here were read-only.

100 actual consecutive MIDI inspections all reported online, with ALSA clients
unchanged at6. Twelve samples across60sec then remained USB/Matrix/connected,
editor connected11/12 (first sample before iPad reconnect), no health failures or
unexpected disconnect. Extra tests cover cleanup and USB route with failed MIDI.

Periodic private status saves and address discovery now run off the relay event
loop. Atomic permissions/fsync remain; a synthetic slow-disk test proves it does
not block other event-loop work.59 Python tests pass. This does not repair the
underlying SD filesystem or certify reboot persistence.

USB did not by itself eliminate the measured latency. iPad read-only sequential/
grouped snapshot means were590/628ms initially; an optimized iPad build measured
674/646ms, and after status-I/O offload762/680ms. Different timing samples do not
establish an action speedup. Build55 is installed and the actual preset/model/
drag responsiveness question is pending user feedback. Do not call lag fixed.
