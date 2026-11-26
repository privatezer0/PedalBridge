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
