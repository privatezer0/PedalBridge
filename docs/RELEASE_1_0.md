# PedalBridge 1.0 — November 30, 2026

Owner release decision: Mac and Raspberry Pi are complete as version 1.0.
The Mac app reports 1.0.0 (28); the Pi runtime reports 1.0.0.

This release changes version metadata and packaging/documentation only. The
Pi image preserves every previously tested source file except __version__ and
its checksum manifest, with stock Pi firmware/kernel and setup state unchanged.
Existing identities, helper selections and tablet protocol remain compatible.

The owner independently flashed the 0.5.4 master and confirmed iPad Pro, A16 iPad
and Android discovered the new Pi, connected and loaded live pedal controls.
The final repeated owner flash also found the Pi on all three tablets.
Live controls were explicitly confirmed on the preceding cycle; the repeat
report confirms discovery.

Packages: signed/notarized/stapled Apple silicon Mac installer, Pi 5 image,
and a guided software installer for existing 64-bit Raspberry Pi OS.
No private accounts, networks, keys or installed machine state are distributed.

First-time naming/Wi-Fi/SSH passed isolated VM tests; the complete fresh physical
wizard remains separate from owner-confirmed Bluetooth discovery/live controls.
Pi Zero 2 is not yet hardware-qualified. QCPad Apple USB distribution still
requires Apple's entitlement approval; development IPAs require provisioned
hardware. These limitations are independent of PedalBridge's 1.0 version.

## Package verification

306 helper tests ran successfully (one skipped). The signed Mac bundle and
installer passed strict signature, hardened-runtime/deployment validation, Apple
notarization, stapler validation and Gatekeeper assessment. No package installation
or running-helper replacement was performed during the owner's flash test.

The release Pi master passed offline e2fsck, source-manifest/privacy checks and
a direct comparison with the tested master: the FAT boot partition, OS/service
configuration, kernel modules and helper source are unchanged except the runtime
version and source checksum manifest. Compressed and decompressed image hashes
were checked after copying back from the isolated builder.

| Artifact | SHA256 |
| --- | --- |
| PedalBridge-Mac-1.0.0-build28-arm64.pkg | `d9592b0af03af341ba975ae0878fa5131ef8dd67ffbfeef06fde4b73fc342ad7` |
| PedalBridge-Pi-1.0.0.img.gz | `59f1d3fb60635b72c9a1bbc3b6b2dd509520c0cd70d1c8741fc072436d695870` |
| Decompressed 6 GiB image | `bb527a9ad3d604a2a87db29de791ac07a99f49508df74797efd19de2925ddc38` |
| PedalBridge-Pi-Setup.zip | `d70f79d647a2d422d175f036165e1fa23fb0eab42d5880c97efe3bbd2781761f` |
