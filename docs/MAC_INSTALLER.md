# Guided Mac installer

`scripts/package_mac_installer.py` packages the existing full Apple-silicon Mac app
for macOS 14 and later. It does not install or start anything on the build Mac,
change audio/network settings, or bundle user preferences. Installer screens explain
USB connections and tablet helper selection. Existing app preferences remain outside
the Applications payload.

Public distribution requires both a hardened-runtime **Developer ID Application**
signature on the app and a **Developer ID Installer** signing identity for the
package. An Apple Development certificate is insufficient. Use an existing Keychain
notarization profile; credentials are never command-line arguments or source files.

```sh
python3 scripts/package_mac_installer.py --app build/PedalBridge.app \
  --output build/PedalBridge-Mac.pkg \
  --installer-identity 'Developer ID Installer: YOUR PUBLISHER' \
  --notary-profile YOUR_EXISTING_KEYCHAIN_PROFILE
```

`--unsigned-preview` is an explicitly labeled local review artifact. It cannot be
combined with a signing identity or notarization profile, and must never be promoted
to the download site or replace a qualified installer mirror.

2026-11-28: an unsigned guided preview was built and expanded successfully; resources
and the arm64/macOS minimum were checked. The current Mac has Apple Development
identities but no Developer ID Application/Installer identities. Public signing,
notarization and fresh-install acceptance remain blocked/pending; no claim that this
preview is a signed release. Tests cover rejecting development signatures/private
runtime data. The owner's working app has not been replaced by this preview.
