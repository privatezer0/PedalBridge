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
sudo rule. Authentication for Cockpit and its terminal uses the existing account.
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
