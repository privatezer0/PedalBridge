# Public PedalBridge 1.0 downloads — November 30, 2026

The owner authorized direct installer downloads from the Bedroom Player Studios
website. Public release: https://github.com/privatezer0/PedalBridge/releases/tag/v1.0.0 .
Published assets are the accepted notarized Mac1.0.0(28) package, Pi1.0.0 image,
guided Pi software ZIP, illustrated card PDF and checksums. GitHub's uploaded
SHA256 digests match the owner Beta Installers copies. Unauthenticated file HEAD
checks passed and verified byte lengths. No development iPad IPAs, accounts,
private keys or runtime settings were uploaded. This publishes existing accepted
packages; it does not claim new device testing or change running helpers.

On-site installation guides and direct attachment downloads:
https://bedroom-player-studios.earnedmorningglory6.chatgpt.site/#download .
Windows is coming soon. Existing standalone Pi setup documentation's older
ZIP-only language is superseded by the two supported installation choices.

---

# PedalBridge 1.0 — November 30, 2026

The owner accepted Mac and Pi as version 1.0. The signed Mac package and Pi image,
illustrated card guide, Raspberry Pi Imager and software-only Pi ZIP are delivered
in the owner's requested Beta Installers folder. Both QCPad development iPad IPAs
and the signed Android beta APK are included unchanged. Checksums accompany them.

Mac: 1.0.0 (28), Developer ID signed, notarized, stapled; Apple silicon/macOS 14+.
Pi: 1.0.0, version-only change to the tested 0.5.4 master, no owner settings.
306 helper tests passed (one skipped); offline Pi filesystem and factory-state
checks passed. The owner confirmed discovery/live controls on all three tablets
after an independent flash; the final repeat found the Pi on all three again. No new physical install,
write or setup-wizard qualification is inferred from packaging.
[Full release notes](RELEASE_1_0.md).

---

# Signed Mac installer — November 30, 2026

[PedalBridge 0.5.3](https://github.com/privatezer0/PedalBridge/releases/tag/v0.5.3)
provides the Developer ID signed, Apple-notarized and stapled Mac installer.
It is an Apple silicon/macOS 14+ testing prerelease, with a remembered first-run
guide. [Installation and qualification details](MAC_INSTALLER.md).

`PedalBridge-Mac-0.5.3-build27-arm64.pkg` — 21,756,906 bytes; SHA256:
`0ec4514053eb12950a514330381ca0a3e54bfb94bbaa9f1fb784c2adffb26ea1`.
Both owner delivery copies and the uploaded release asset were fully read back.
The working installed helper, presets, studio audio and network settings were
preserved. Fresh physical Mac permission/tablet acceptance remains outstanding.

The new Pi image is a private qualification candidate and is deliberately absent
from this release. VM tests do not qualify Pi radio/USB behavior. Android remains
beta; no Android testing or installs were done during this packaging work.

---

# Earlier public platform delivery — November27,2026

Source repository is public; full-history secret scanning found no credentials.
StadiumPad’s single generic API-key match was ordinary schema documentation,
reviewed as a false positive. Private keys, accounts, runtime configuration,
owner preset/capture/audio files and local diagnostic reports remain excluded.

Downloads: [v0.4.12](https://github.com/privatezer0/PedalBridge/releases/tag/v0.4.12).

| Installer | SHA256 |
| --- | --- |
| [PedalBridge-Mac-0.4.12-arm64.zip](https://github.com/privatezer0/PedalBridge/releases/download/v0.4.12/PedalBridge-Mac-0.4.12-arm64.zip) | `82e73a5c940b69cdb04bae3fd973ef9283ed81a1031f9a25170bf6c88aeda7fd` |
| [PedalBridge-Pi-0.4.12-installer.tar.gz](https://github.com/privatezer0/PedalBridge/releases/download/v0.4.12/PedalBridge-Pi-0.4.12-installer.tar.gz) | `97f7b599ec7b0e4e66621008d2ad770153070e03008282f78d56ffe18f0f89f1` |

All listed packages were fully SHA256 read back in both owner installer mirrors.
Mac applications are development signed, not notarized.

211 tests and signed Mac build pass. Generic Pi installer package contents and
source hashes were verified. It installs onto an existing64-bit Raspberry Pi OS;
it is not an SD-card image. It has not been exercised on a fresh physical Pi.
The owner’s running Mac/Pi helper and audio/pedal settings were left unchanged.
Both pedal adapters are included; no owner network or Codex account is bundled.

## 2026-11-28 packaging and website work

A guided Mac `.pkg` builder now requires Developer ID Application hardened-runtime
signing and a Developer ID Installer identity, with optional Keychain-backed
notarization/stapling. The local unsigned preview was built and expanded; it is
not a public installer or release-mirror replacement. See [Mac installer](MAC_INSTALLER.md).

The new `website/dist` static source is a private-preview download/guide site for
QCPad, StadiumPad and PedalBridge. It contains original illustrative layouts,
transport explanations, platform compatibility and interactive setup guidance.
Private hosted deployment succeeded; desktop navigation/setup choices were checked.
No beta invitation, new public audience, paid domain or release-ready claim.
Domain selection and yearly budget await the owner. Public Pi-image and full USB
TestFlight qualification remain open; existing public source links are development
links. No credentials, owner presets, actual serial numbers or signup data included.
