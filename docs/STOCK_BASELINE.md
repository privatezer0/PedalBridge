# Official OS control image

The owner requested a clean headless control after the custom appliance did not
bring up Wi-Fi or wired networking. This is a diagnostic baseline, not a new
PedalBridge release. No PedalBridge, Codex, Cockpit, custom AP or custom startup
services are installed in it.

Use the official Raspberry Pi OS Lite64 image from:
https://downloads.raspberrypi.com/raspios_lite_arm64/images/raspios_lite_arm64-2026-10-06/2026-10-06-raspios-trixie-arm64-lite.img.xz

Official expanded SHA256:
`b8a393dc1c3701450b5fffbfe74368a98fb6eab7415ce456cc0cead886ea8780`.
The current official catalog confirmed that hash. Expanded size3,078,619,136bytes.
Root partition hash was identical before/after headless configuration; original
config.txt, cmdline.txt, network-config and meta-data were preserved. Vendor
partition layout and first-boot behavior remain stock.

Only boot user-data supplies normal cloud-init configuration: hostname pi-stock,
owner administration account/key, local password hash, SSH key authentication,
and the standard systemctl enable --now ssh runcmd. No package update/upgrade
or extra package install is requested. Cloud-init schema validation passed in
ARM Linux. This is configuration/schema validation, not a physical boot claim.
The credentials, configured image, raw captures and private configuration are
owner-private and must never be committed.

Official configuration references:
https://www.raspberrypi.com/documentation/computers/imager.html
https://www.raspberrypi.com/news/cloud-init-on-raspberry-pi-os/

For this baseline use the direct Mac–Pi Ethernet connection with temporary DHCP
limited to the actual adapter. There is no custom hotspot. Verify the full image
copy, eject the card, then qualify actual boot and SSH before reinstalling any
PedalBridge software. Preserve original owner file backups and the custom image
outside the delivery/share folders. Do not substitute the stock control for the
PedalBridge installer in Latest Version.

Current status: prepared and schema-validated; native macOS write finished,
full read-back verification and actual Pi SSH boot check are pending.
