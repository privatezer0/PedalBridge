# PedalBridge Pi 1.0 — owner accepted

The owner accepted the Pi appliance as 1.0 on November 30. One independent fresh
flash connected and loaded live controls on all three test tablets; the final
repeat also found the Pi on all three tablets. Version 1.0 changes only the runtime version and checksum
manifest from the tested 0.5.4 master. See [release record](RELEASE_1_0.md).

The earlier implementation and qualification notes follow chronologically;
read the latest dated acceptance together with the individual test limits.

---

# Bluetooth-first Pi appliance — work in progress

Owner requested plug-in setup again on November 30: write an image, boot the Pi,
find it from the tablet over Bluetooth, then choose its PedalBridge name. SSH must
also be enabled on Ethernet. This supersedes the earlier ZIP-only direction;
the standalone ZIP remains available for users with their own working Pi OS.

The new image starts the common helper directly. It has no dependency on a user
created in Imager, Wi-Fi country, a home network, a hotspot or a custom first-boot
installer. It retains official Pi firmware/kernel and installs the same runtime,
USB adapters and typed/no-replay editor engine as the software package.

The tablet configures a persistent helper display name; it does not rename pedals
or alter a studio computer's hostname. The Bluetooth identity remains stable.
Naming restarts the helper after replying, so clients reconnect with fresh state.

Ethernet uses stock NetworkManager DHCP. SSH is enabled with unique host keys
created locally; there is no shared enabled login or personal SSH key in the
image. Optional first setup from the tablet creates the owner's SSH login, only
on a factory appliance with no existing interactive owner. Existing owner
accounts can never be overwritten/reset through this operation. Password input
travels through the existing private helper connection and chpasswd stdin; it is
not logged, echoed, stored in a setup file or sent as a command-line argument.

Wi-Fi is optional. An explicitly requested first Wi-Fi join sets its country and
creates unique local hotspot credentials for future fallback. Neither is a gate
for Bluetooth or wired SSH startup. The troubleshooting dashboard remains off.

The image uses a fixed 6 GiB root prepared and checked offline. The original Pi
bootloader, kernel, DTBs and modules remain from the verified official base. The
stock interactive user wizard is masked only in this dedicated appliance image.
The image contains no owner account, home network, Codex login or helper identity.

Current tests/builds are candidates. VM startup tests cannot qualify the Pi's
Bluetooth/Wi-Fi/USB radio paths or prove successful physical card flashing. Do
not publish an image as ready until actual Pi first boot, tablet setup, SSH,
reboot and pedestal connection checks pass. Preserve the owner's working card
and full iOS builds; use a separate spare for qualification.

## November 30 qualification

The unconfigured candidate booted in an isolated ARM64 VM without an owner,
saved Wi-Fi, cloud seed or internet access. The common helper and SSH started;
the real typed settings service created a synthetic owner's SSH login, saved a
bridge name and reconnected with the same certificate. SSH login, service status
and reboot persistence passed. The VM-only copy contains generic virtual-machine
kernel modules and test credentials; neither belongs in the unbooted master.

This does not qualify physical Pi Bluetooth, Ethernet, USB, card flashing or
Pi Zero 2 compatibility. A spare-card Pi 5 boot and actual tablet Bluetooth setup
are still required before distribution. Installed owner applications and the
working Pi card remain unchanged.

## Owner fresh-flash connection acceptance — November 30

After QCPad60 and StadiumPad69 client recovery fixes, the owner independently
flashed the same0.5.4 candidate again. Owner explicitly confirmed all three test
tablets (Pro, A16 and Android) discovered the Pi, connected, and loaded live grids
and controls. The agent did not write or modify this card or change the helper
configuration during that walkthrough. Record this as owner-observed physical
fresh-flash discovery/connection acceptance, separate from the earlier VM tests.

This supersedes earlier discovery/connection-pending notes for those devices.
It does not establish per-app/transport write coverage, every edit operation,
name/Wi-Fi/SSH setup acceptance or Pi Zero2 compatibility. The immutable image
and existing software releases were not rebuilt or republished for this result.
