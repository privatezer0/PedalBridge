# Guided Pi installer checks — November 30, 2026

The recommended path is official Raspberry Pi OS Lite (64-bit) plus the guided
software ZIP. The custom OS-image prototype is withdrawn from release consideration.

The unmodified official base image (2026-10-06) was checked against its published
compressed checksum and its full extracted checksum. Its write and complete
read-back verification passed on the owner's approved spare card, using official
Raspberry Pi Imager with normal headless setup files. The earlier custom 8 GiB
image failed verification on that same spare. No media-failure conclusion is
justified by that result.

The guided ZIP was installed on a fresh ARM64 stock-OS virtual test system with
no previous PedalBridge. The real name/country/network prompts, package download,
native MIDI build, helper installation and automatic-start configuration passed.
Rerunning the installed setup and rebooting preserved the helper identity, hotspot
profile, SSH host keys and login's authorized key. The helper stayed enabled and
active, with the troubleshooting web page off.

Testing caught stock cloud-init restoring an old hosts entry. The installer now
updates its supported hosts template as well as the current hosts file, preserving
other aliases and backing up the originals. The chosen name resolves after reboot.
280 helper/setup tests pass, including hidden-password handling, UUID-only network
cloning, failed-join recovery, name validation and hosts-template preservation.

Virtual tests do not qualify Pi Bluetooth/Wi-Fi radios or pedal USB behavior.
Booting the prepared spare and completing those physical checks remains necessary.
The working Pi/card, pedal presets, installed Mac helper and tablet apps were not
changed. The public ZIP contains no owner login, Wi-Fi settings, SSH key, helper
identity, Codex account or signing key; owner-specific first-boot files remain
private and separate from the downloadable installer.
