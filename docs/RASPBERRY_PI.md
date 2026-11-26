# PedalBridge Pi 5 appliance — 0.3.1 development image

This is an owner-specific, preinstalled **Raspberry Pi OS Lite 64-bit** image for
Pi 5. Build/cache/VM work is on external storage. The official OS's Pi firmware,
kernels, boot partition and root PARTUUID are retained. The filesystem stays within
the verified 8 GiB image; larger cards work but are not expanded at unattended
boot. Capacity expansion is separate, after the media is qualified.
The image and private setup sheet contain per-unit access credentials: keep both
private and never publish them or commit them to Git.

## Turn it on

1. Insert the flashed card, connect the pedal's USB to the **Pi**, and power it.
   Ethernet is optional; this owner's home setup uses Wi-Fi.
2. On the tablet, join the unit-specific **PedalBridge-…** Wi-Fi hotspot using
   the private setup sheet's Wi-Fi password. Open `https://10.77.0.1:9090`.
   For home-network access, use **Network → Join another Wi-Fi network**, enter
   the home network details on the Pi dashboard, then select **Join Wi-Fi**.
   The Pi's hotspot disconnects when its single radio joins the home network.
   Reconnect the tablet to that same home Wi-Fi and open
   `https://pedalbridge.local:9090`. No card reflash is required for this setup.
3. Sign in as `piadmin`, using that sheet's dashboard password. Cockpit generates
   its own HTTPS certificate on first boot. On first use, verify the local Pi's
   certificate via your trusted SSH connection before accepting it in the browser.
4. The PedalBridge dashboard shows Stadium/QC status and the private tablet pairing
   link. It has Start/Stop/Restart, Stadium discovery/address/route configuration,
   hotspot/client Wi-Fi controls, logs, and **Open terminal**.
5. In StadiumPad (iOS/Android) or QCPad, choose **Find PedalBridge**. Pi candidates
   offer **Open dashboard to pair**. Paste the private pairing link once; later
   app launches reconnect using their saved TLS pin/token. Discovery contains only
   location/version/dashboard metadata; it never establishes trust or exposes keys.
6. SSH uses the dedicated owner key supplied alongside the setup sheet. Password
   SSH/root login is disabled. The browser uses the separate Linux account password.

The dashboard's browser shell runs as `piadmin`; normal sudo uses its password.
Only the root-owned, typed `pedalbridge-admin` helper is allowlisted without an
additional sudo prompt, so dashboard actions work after one authenticated login.
The relay itself runs unprivileged as `pedalbridge`, with owner-only state/backups,
limited QC HID permissions and audio-group MIDI access. No unauthenticated shell,
HTTP control port, generic MIDI sender or arbitrary command API is added.

## Codex and development

Official Codex CLI **0.172.0 ARM64** is installed, verified against the release
asset digest. Its Apache licence is included. Configuration uses workspace-write
sandboxing and on-request approvals. No Mac authentication store, API key, GitHub
credential or ChatGPT token is copied into the image. In the terminal run:

```sh
codex login --device-auth
cd ~/Projects/PedalBridge
codex
```

Complete that one-time account login yourself. Codex needs Internet, available
when the Pi joins home Wi-Fi. Local tablet/pedal editing works without Internet.
The single onboard Wi-Fi radio uses either AP or client mode; joining home Wi-Fi
replaces the hotspot. Before leaving home for standalone use, select **Enable
portable hotspot** in the dashboard, then reconnect the tablet to that hotspot.
Version0.3.1 restores the hotspot if a home-Wi-Fi activation fails or times out.
The hotspot profile remains eligible when the saved home network is absent. US regulatory region is
configured for this owner's unit. No Mac network settings are changed.

The editable source checkout is separate from the root-owned installed relay under
`/opt/pedalbridge/source`. Installing changes requires an explicit deployment;
editing the workspace does not silently change a running pedal service. Source is
bundled; private GitHub push authentication still requires your own login.

## Build from source

Use an ARM64 Debian/Trixie Linux machine or isolated VM. No Pi hardware is required
to prepare the filesystem. `pi/build-image.sh` takes **files only**, rejects block
paths/existing output, and uses loop devices inside Linux. Do not run it against
this studio Mac or a physical disk. Use the verified official OS manifest and a
private provision JSON containing generated per-unit password, hotspot name/key
and the owner's SSH **public** key. It is consumed from a temporary chroot `/run`,
never retained in the resulting image.

```sh
sudo pi/build-image.sh BASE.img SOURCE.tar PRIVATE-PROVISION.json CODEX.tar.gz OUTPUT.img
```

The owner source archive includes a Git bundle of the published source so the
editable checkout retains history; no GitHub credentials are bundled.

`pi/install-root.sh` installs packages/dependencies offline into the image; first
boot requires no downloads. Cockpit supplies its authenticated shell/system UI.
The service owns a separate state directory and generates new pairing identities
and host keys on the actual Pi. The base OS placeholder account remains nologin.
Pi EEPROM auto-update is disabled in this appliance; no pedal firmware is changed.

## Qualification and remaining physical checks

- Official expanded OS SHA256 checked against Raspberry Pi's Imager catalogue.
- Pinned official Codex asset SHA256 checked; ARM64 binary executed successfully.
- 32 Python tests pass on Mac, and the bridge suite passes in the ARM64 image.
- Booted a separate copy with a generic ARM64 VM kernel/modules, leaving the
  deliverable's Pi kernel/firmware untouched. SSH key login, boot-time relay,
  Cockpit account login, authenticated dashboard, real Stop/Start, private pairing
  display and browser terminal command roundtrip pass. Dashboard tablet/desktop
  layout checks pass. VM tests do not emulate Pi Wi-Fi or pedal USB hardware.
- Linux QC tuner/tap maps only to a raw MIDI endpoint sharing the selected HID's
  exact USB ancestry. No endpoint-name fallback. Synthetic identity/refusal checks
  pass; physical Linux sends, Stadium USB networking/Matrix and QC HID/USB still
  require Pi qualification. Existing Mac hardware results are not Pi evidence.
- When the Pi arrives: cold boot/AP DHCP/mDNS, both tablet platforms, USB unplug/
  replug, stale lease refusal, no-Internet operation, power-loss recovery and
  explicitly approved spare-only hardware edits/restoration remain to be checked.

References: [official Pi OS downloads](https://www.raspberrypi.com/software/operating-systems/),
[NetworkManager hotspot guide](https://www.raspberrypi.com/tutorials/host-a-hotel-wifi-hotspot/),
[Cockpit](https://cockpit-project.org/),
[official Codex CLI](https://github.com/openai/codex),
[Codex authentication](https://developers.openai.com/codex/auth).

## Saved-image recheck and macOS copy method — November 25, 2026

The saved 8 GiB image was rechecked in an ARM64 QEMU VM using a disposable
qcow2 overlay. The generic test kernel requires its matching modules in that
overlay; the Pi image retains its Raspberry Pi kernel/modules and remains
unchanged. With the test modules, a normal VM boot mounted the FAT boot volume,
started PedalBridge, SSH and Cockpit, passed authenticated dashboard/terminal-page
checks, and ran Codex 0.172.0. This is software boot evidence, not Pi 5 firmware,
Wi-Fi AP or USB-pedal hardware qualification.

For the next owner-card attempt, use macOS `/bin/dd` with 1 MiB blocks to copy the
verified image, then `/bin/sync` and `/usr/bin/cmp` limited to the exact image length.
The small permission launcher only obtains the explicitly approved removable-card
handle; dd transfers all image bytes and cmp performs the comparison. Do not call
a card ready on dd success alone. Earlier Imager and custom-writer readbacks failed,
including data differing in the last 32 MiB. A subsequent tiny test passed but a
whole-tail repair failed, so neither that test nor image bootability establishes
card reliability. No root cause has been proven. The owner confirmed the reader is
already directly attached; hub entries in the registry may be internal to it and
do not establish an external dock or a hub fault.

The native macOS attempt completed all 8 GiB with dd exit 0, but cmp exited 1
at one-based byte 8,556,380,161, exactly the start of the previously identified
32 MiB tail. Thus no complete card verification or ready-to-boot delivery was
achieved. cmp stopped at its first difference; it did not verify the remaining
tail. The saved software image remains unchanged. This independently reproduces
the mismatch using macOS's own transfer/comparison tools, but does not establish
which storage component or OS path caused it. Further full-image rewrites stopped.

## Replacement card delivered — November 25, 2026

A different128GB microSD passed the native macOS method: dd exit0, cmp exit0
after all8,589,934,592image bytes compared equal. The card was safely ejected.
Before erasure, the owner's requested backup was completed and all909non-system
files/6,778,751,363bytes compared equal on external storage. Additional files not
included in the Finder photo selection were preserved separately, with no
unrelated destination files overwritten. Private inventories and receipts stay
outside Git. The saved image remains identical to the previously tested image.

This delivers a verified image copy, not a full-card capacity certification or
a physical Pi5 hardware pass. The earlier-card failure cause is not proven,
although the same image and native method succeeded on the replacement.

## Physical startup correction — 0.3.1

The first real0.3.0 boot expanded the filesystem, then recorded10ext4 metadata
errors (block-bitmap validation and directory lookup). Systemd had started, but
PedalBridge initialization did not finish, Wi-Fi remained disabled, and no
persistent journal entries were written. This establishes filesystem corruption
after expansion; it does not prove whether storage or power caused it.

The corrective image disables the OS cmdline resize flag and application growpart/
resize2fs path. NetworkManager networking/Wi-Fi are enabled offline, and initial
AP activation precedes account initialization. Home-client activation has bounded
timeouts and a portable-hotspot fallback. A small credential-free
`pedalbridge-boot-status.json` on the FAT boot partition records startup stage,
root read-only state, radio/device status and voltage flags, for HDMI-free checks.

40unit tests pass, including retained kernel root identity, no unmarked image-root
writes, Wi-Fi state preservation, client success/failure/timeout behavior and
boot-report mount/credential guards. These tests do not certify radio operation
on physical Pi hardware. Requalify the new image on the Pi; never treat an8GiB
copy verification as a full-card capacity test.

Cold-boot validation also exposed an ordering cycle: firstboot depended on
NetworkManager/basic.target while ordering itself before cockpit.socket, which
precedes sockets.target/basic.target. Removed the cockpit.socket ordering edge;
SSH/relay still start after initialization. Validate actual socket activation on
a fresh boot, rather than only rechecking after the firstboot marker exists.

Corrective0.3.1 image build froma65c09a passed40tests in the sealed ARM root.
A separate cold-boot VM copy then brought firstboot, PedalBridge, SSH and
cockpit.socket online with no ordering cycle; authenticated dashboard and terminal
pages loaded. FAT was mounted normally and the boot report reached complete with
radio enabled. The VM has no physical Pi Wi-Fi device. The final shipped root was
inspected read-only: clean ext4/errorcount0, empty machine-id, no generated SSH
host keys or provisioned marker, offline radio enabled, corrected systemd unit.
Pi5 kernel/DTB/initramfs and original root PARTUUID remain intact; resize is absent.
Both owner delivery archives passed complete SHA256 readbacks. Physical hotspot,
USB pedals and client/AP switching still require actual Pi qualification.

The owner-authorized corrective0.3.1 copy to the128GB card passed native macOS
`dd` and `cmp` across all8,589,934,592bytes, then was safely ejected. The
original909files/6.78GB remain backed up and previously compared equal on Alian.
This verifies the image copy, not actual Pi Wi-Fi/USB operation or full card
capacity. The next step is a real Pi hotspot boot check without Ethernet/HDMI.

Actual031card inspection after a second missing-hotspot attempt: root stayed
within the8GiB image, ext4state1/errorcount0, mountcount advanced7to8, and
a32-character machine ID persisted. Linux therefore did start. The custom
provisioned marker and FAT boot-status report were absent; saved Wi-Fi remained
enabled and AP profile matched the private sheet. No saved journal files were
found. These facts establish incomplete startup, not its cause or live radio
state. Shipped brcmfmac/cfg80211 modules are ARM64 with matching Pi kernel
vermagic; VFAT is built in. No speculative rewrite followed. Owner has an
official supply and HDMI cable arriving for physical console diagnosis.

Further read-only checks: installed firstboot unit/helpers exist and its
multi-user enable link resolves correctly. NetworkManager has its normal
keyfile configuration. macOS diskutil verifyVolume used fsck_msdos -n on the
actual FAT boot partition and exited0; its read-only mount was preserved.
The base userconfig.service still starts an interactive account-setup dialog
on tty8 despite the preconfigured appliance user. Its ordering after
network.target means it alone does not explain the absent hotspot/firstboot
report. Do not present that secondary headless-setup defect as a proven root
cause. Remaining actual boot-ID, early key-generation and boot-record reads
await OS disk access; no live boot trace or exact startup blocker is yet known.

Retained read-only access completed the remaining checks: actual MBR signature
27b94958 matches both boot/fstab references. The actual Pi initramfs contains
matching6.18.50+rpt-rpi-2712 modules; its resize/ID-rewrite hooks require the
absent resize argument. No generated SSH host keys, wtmp boot records or saved
pstore/crash evidence were found. Both read handle and card were cleanly closed/
ejected without writes. Exact startup failure remains unknown pending a live
console; do not infer it from fan behavior or claim the app alone explains an
absent AP. A working NetworkManager hotspot is independent of the relay app.

Direct Ethernet diagnostic (owner-authorized): the new physical link appeared
on Mac USB Ethernet en14, not built-in en0. Temporary native bootpd was limited
to en14 with a172.31.254.10–20 pool; UDP67 binding verified, no gateway/DNS
sharing or global Internet Sharing enabled. Link negotiated1Gb/s full-duplex.
After a link reset and owner Pi power-cycle with DHCP running, several minutes
of capture and NIC counters showed zero received Pi packets/no DHCP request,
ARP or IPv6 announcement. No Pi address/SSH session was obtained. This broadens
the failure beyond the relay/hotspot but does not identify a boot/power cause.
Stopped DHCP/capture, removed temporary alias, verified Ethernet remains DHCP
and original Mac default gateway/interface stayed unchanged. Raw captures and
root-helper logs remain private/ignored. No card/pedal/firmware/audio changes.
Official supply and live HDMI console are the next physical diagnostic evidence.
