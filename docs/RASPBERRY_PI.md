# Raspberry Pi headless / AP plan — hardware pending

The Pi arrives after the Mac milestone. Do not label this plan a tested Pi build.

- Raspberry Pi OS 64-bit with NetworkManager; confirm the actual Pi model's USB
  ports, power budget and Wi-Fi AP support. Prefer a reliable powered hub if the
  attached gear/power arrangement requires one; do not connect host ports together.
- Run the same Python bridge as an unprivileged systemd service, with a private
  state directory, restart on failure and explicit access to ALSA MIDI. Do not run
  the pedal service as root. Serve only pinned TLS; advertise `_pedalbridge._tcp`.
- Use a dedicated NetworkManager AP profile with WPA2/WPA3 as supported, a unique
  per-unit passphrase, DHCP and a fixed private gateway. No internet is required
  for local tablet control. Keep the existing USB Stadium network in a separate
  subnet. Do not assume the tablet will retain the AP without confirming its
  “no internet” behavior on both iPadOS and Android.
- Configure the regulatory country during provisioning. Store passphrases outside
  Git, command history and logs. Print a per-unit network QR and separate private
  PedalBridge pairing QR before the first headless trip; provide a physical/local
  recovery procedure. Headless pairing must not depend on a cloud account.
- AP is independent of Studio/LAN mode. A single Wi-Fi radio cannot be assumed to
  stay joined to a venue network while hosting an AP. Stadium-to-Pi USB is the
  normal portable path. A second radio/Ethernet may be needed for uplink scenarios.
- First-boot setup must select AP vs LAN deliberately, have a bounded fallback,
  preserve SSH/network recovery and never silently alter a studio Mac's Wi-Fi.
- Qualify cold boot, tablet reconnect/sleep, USB unplug/replug, power loss, stale
  leases, Matrix mute/solo restoration and loss of internet before a stage release.

Primary references, checked November 24, 2026:
[official Raspberry Pi hotspot tutorial](https://www.raspberrypi.com/tutorials/host-a-hotel-wifi-hotspot/)
and [Raspberry Pi configuration / NetworkManager](https://www.raspberrypi.com/documentation/computers/configuration.html).
No AP commands have been executed on the owner's Mac. A tested systemd unit/AP
installer will be added after the hardware is available and its interfaces verified.
