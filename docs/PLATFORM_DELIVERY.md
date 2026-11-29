# Public platform delivery — November27,2026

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
