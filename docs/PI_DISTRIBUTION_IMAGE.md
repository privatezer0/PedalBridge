# Custom image prototype withdrawn — November 30, 2026

Use official Raspberry Pi OS Lite (64-bit) and the [guided software installer](PI_SETUP.md).
The custom-image prototype failed physical-card read-back verification and is not
a release download. The records below are historical; do not distribute these images.

---

# Current clean-image setup — PedalBridge 0.5.3

See [the short setup guide](QUICK_START.md). Raspberry Pi Imager 2 uses the
provided catalog to offer its normal login, country, Wi-Fi and SSH wizard. No
additional setup JSON file is required. An explicit legacy setup file remains
supported for older callers. Home Wi-Fi is retained even when the first boot
happens away from home, without altering the original Imager profile.

The clean official-base build passed offline filesystem checking, privacy and
ARM64 dependency audits. A separate disposable VM copy completed first setup,
started the helper and SSH, and reconnected after reboot with the same host keys,
hotspot settings and helper identity. The dashboard stayed off. The product
image itself has never been booted or populated with those test accounts/keys.
The final image also retains the exact Imager-selected home profile when that
network is unavailable at first boot. Its separate VM acceptance includes real
NetworkManager profile commands; unit tests alone do not qualify this path.

Real Pi5 radio, USB and reboot acceptance remains required before publishing the
image. VM results do not qualify hardware. The working owner Pi/card is untouched.
The older candidate receipts below are historical and must not be distributed.

## Corrected candidate — November 30, 2026

The country-preparation correction below is included in this private candidate.
Compressed size: 863,179,524 bytes. Extracted size: 8 GiB.

| File | SHA256 |
| --- | --- |
| `PedalBridge-Pi-0.5.3.img.xz` | `51549fbe576aa98c78ed56e3e483043e9cd23f304d57098aaee77c9d3d5b524c` |
| Extracted image | `ad301d60df127099b8f4c5c13d37e4a9136cd2ac57c32c54242cdbe0dd3c0ccb` |

Offline filesystem and privacy audits pass; 272 helper tests pass. The product
image contains no test accounts, SSH keys, home network or helper identity.
A separately seeded copy of this exact packaged source completed normal fresh
startup and SSH, retained the unavailable Imager home network in NetworkManager,
and rebooted with unchanged SSH keys, hotspot profile and helper identity. The
dashboard stayed inactive. Virtual machines have no Pi radio or pedal attached.
Physical Pi 5 first-start, radio, USB and reboot acceptance is still required
before publishing the image or promoting it into owner installer folders.

## Superseded candidate receipt — November 30, 2026

Do not distribute this intermediate image. A first-start test with an unavailable
Imager Wi-Fi network exposed a stock Netplan/raspi-config generator wait. The
corrected image must receive new checksums and repeat the acceptance checks.

Built from the verified official Raspberry Pi OS Lite 64-bit image dated
2026-10-06. The clean product is 8 GiB, compressed to 862,028,868 bytes.

| File | SHA256 |
| --- | --- |
| `PedalBridge-Pi-0.5.3.img.xz` | `d73659c2afce695944b8885ad3ad040e960d18ee3ffbab43b6a4708e3622a80c` |
| Extracted image | `ceef4b415bbb8103e5c7b6e1c31f4d8c1f6fd20d14fb2c1028c4f1f70810a309` |

Both compressed and extracted bytes were fully read back. Offline filesystem
checks, 17 provisioning/privacy checks and ARM64 dependency imports passed.
The final source uses NetworkManager's supported `UUID` listing field when
retaining a home profile; intermediate images using `connection.uuid` are retired.
The 269 helper tests pass. Physical Pi 5 acceptance remains outstanding; these
hashes identify a private qualification candidate, not an available public download.

## Country preparation correction

An image-only oneshot prepares the selected Wi-Fi country before cloud-init's
local stage. It persists the normal `cfg80211.ieee80211_regdom` boot setting and
module setting, applies it to the current radio, and removes only the duplicate
country line from Imager's network seed. All other seed bytes are preserved,
including the chosen network and password. It does not change OS/vendor binaries,
disable cloud-init, change login/SSH choices or run on an existing owner Pi.

This avoids the observed Netplan generator invoking raspi-config while PID 1
waits for that generator. The disposable ARM64 VM then completed fresh setup,
SSH and helper startup, retained an unavailable home network, and passed a normal
reboot with unchanged host keys, hotspot and helper identity. The dashboard stayed
off. These are VM results; physical radio/USB acceptance remains required.

---

# Clean Pi image — qualification candidate, not a beta download

The distribution recipe under `pi/distribution` starts from an unprovisioned
**official 64-bit Raspberry Pi OS Lite** image. It does not clone the running
studio Pi or use the older owner-specific `pi/build-image.sh`. It builds an image
file on an isolated ARM64 Linux host; it never flashes a block device or changes
the current Pi. The base must match its official SHA256 and public installer source
must match every manifest entry. The marked offline installer refuses a base with
an existing regular owner login. Root is expanded offline within the 8 GiB image,
then checked offline; physical first boot must not resize it.

No owner login, password, Wi-Fi network, SSH key, Codex account, helper certificate,
token or saved preset is supplied. Imager/cloud-init provisioning stays enabled;
users create their own login/SSH/network settings. Bluetooth is the tablet control
path. The troubleshooting dashboard remains off. Home Wi-Fi is optional for pedal
control; an existing independently configured Wi-Fi connection is preserved.
Hotspot credentials are generated separately on each destination, never in Git.

## Guided user setup flow

1. Choose the verified PedalBridge image in Raspberry Pi Imager.
2. Use Imager's setup pages to choose a Pi name, your own username, SSH method and
   (optionally) home Wi-Fi. Do not reuse a sample/shared password.
3. Write and verify the card. No additional setup file is needed. Older callers
   can still supply an explicit `pedalbridge-setup.json`; normal users should use
   the Imager pages instead.
4. Boot on the official Pi power supply. The first-boot helper checks the chosen
   login and Wi-Fi country and generates this unit's hotspot. Incomplete or
   ambiguous settings stop initialization with a clear journal message. It never
   invents an owner account or replaces existing networks.
5. Connect a pedal by USB. Select the nearby Pi from the tablet's PedalBridge page.
   Use that page for home Wi-Fi, status and service restart. SSH uses your Imager
   login. Enable the web dashboard only for troubleshooting.

## Remaining gates

The source policy tests and shell syntax checks pass. The candidate build receipt below records current progress; physical boot remains
unqualified. The downloadable setup-file wizard and ARM64 build/audit have since passed the
checks recorded below. Imager customization, actual Pi5 boot/SSH/radio/USB tests
and reboot persistence are still required.
A spare card is needed for physical acceptance; the owner's working card must not
be rewritten. A VM boot cannot qualify Pi firmware or its Bluetooth/Wi-Fi radio.
Do not publish a candidate as a ready-to-use image before these checks pass.

Official starting points:
[Raspberry Pi Imager](https://www.raspberrypi.com/documentation/computers/imager.html),
[headless setup](https://www.raspberrypi.com/documentation/computers/getting-started.html).

## Candidate build receipt — November 28, 2026

The new recipe has now built an 8 GiB candidate in an isolated ARM64 Linux VM.
Official compressed base checksum was retrieved from Raspberry Pi and matched;
the extracted stock base also matched its recorded checksum. Offline ext4 checking
passed after final unmount. Product image SHA256:
`1ff22a3e2c7401541d6241ce37083a737ad9e2249ff5c36f3ec15a9e66a113a0`.
The copy brought back to the Mac matches that complete hash.

Fourteen read-only audit checks passed: only the official locked/nologin placeholder,
no owner homes/SSH authorization/host keys/Wi-Fi profiles/helper identity/Codex login,
empty machine ID, dashboard off, helper enabled, cloud-init preserved, fixed root and
Pi5 firmware present. ARM64 native dependency imports also passed using the same
PYTHONPATH as the service. The official stock image contains a locked `pi` UID1000
placeholder; it is allowed only while disabled, and cannot satisfy guided owner
setup until Imager configures a usable login. No existing Pi card was written.

This receipt supersedes the earlier “not yet built” gate; image boot/Imager/radio,
actual Pi5 USB acceptance and reboot persistence remain unqualified. The candidate
stays in private development storage, not the public downloads or release mirrors.

Source follow-up before the next candidate: first boot retains an active Imager
home connection by cloning it locally into the helper's named profile (higher
priority than the hotspot), preserving the original profile/UUID. Missing home Wi-Fi
is never guessed. Native network/radio readiness is written offline; first boot
unblocks the destination's Wi-Fi/Bluetooth after country selection. Seven setup
policy tests pass. Candidate2 predates these follow-ups and must not be promoted;
a fresh image build and physical acceptance are still required.


Candidate3 was built with the follow-ups above. Its complete 8GiB SHA-256 is
`67202b7f51cbeb7602465839f5aaecc1302f4a0c5495625a6fadc6ee670d9bc3`.
Sixteen read-only provisioning/radio-state checks and ARM64 dependency imports
pass. The product has no owner accounts, home credentials, SSH authorized keys,
Codex state or helper identity. It remains private and unqualified for distribution
until fresh Imager setup, real Pi5 boot, radio, pedal USB and reboot tests pass.

VM fixture troubleshooting found that this OS reads its cloud-init seed from the
FAT boot volume. A separately attached CIDATA test disk was shadowed by the stock
boot seed and left the locked user placeholder unchanged. Test-only SSH keys and
setup files belong in a disposable boot fixture, never in the product image.
The working owner's Pi and its card were not modified.


Boot-fixture follow-up: the real stock unit ordering exposed a cycle: multi-user
setup waited for cloud-final, while cloud-final waits for multi-user.target.
First setup now waits for cloud-config (account creation already ran in the init
stage), removing the cycle. Eight policy tests pass, 244 helper tests total.
Candidate3 predates this fix and must not ship. A corrected image and actual boot
acceptance remain required. The disposable VM fixture also needs SSH startup
diagnosis; no VM SSH or physical Pi qualification is claimed.


Native read-only inspection of the disposable VM root (after replaying its journal
only on a copied filesystem file) found another image bug: the stock SSH host-key
unit requires first-boot semantics, while an empty machine-id explicitly means
not-first-boot. Installer now writes the standard `uninitialized` marker and an
explicit preset for appliance services/dashboard-off, preserving stock SSH/login
choices. No shared host keys are included. See systemd's primary documentation:
https://freedesktop.org/software/systemd/man/devel/machine-id.html
The test seed must also retain the stock `ssh_deletekeys: false`; the distro
disables cloud-init key generation because its stock systemd unit generates keys.
A corrected candidate and real boot acceptance are still required.

## Corrected candidate4 receipt — November28,2026

Fresh official-base build includes the startup-order and first-boot identity fixes.
Complete uncompressed8GiB SHA256 after transfer:
`23807ae01c8c8d478ef85f14a5d4061c867eb9a164f46b86f394d1528d3f04d6`.
Offline filesystem check,18 privacy/provisioning/firmware checks and ARM64 dependency
imports pass.245 helper tests pass. No physical card was written.

A separate disposable VM fixture, with private test-only Imager-equivalent boot
configuration and a fresh test SSH key, reaches SSH. SSH survives reboot with strict
host-key checking; the dashboard remains disabled. The fixture and its account/key
are not in the product image. The stock networkd-online wait delays later services
in this VM. Full helper first-boot setup does not complete there; actual Pi radios,
helper startup, home/AP fallback, USB pedals and reboot acceptance remain pending.
No actual Pi qualification follows from the VM's SSH result. Candidate4 remains
private, outside public downloads and owner release mirrors. The working owner's
Pi and all its settings/cards were left untouched.
