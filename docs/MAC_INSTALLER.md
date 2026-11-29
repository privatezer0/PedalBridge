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


Signing follow-up: the owner approved creation of both Developer ID certificate
types. Both certificates were issued and matched to separate private keys held
only on the build Mac. `build_mac.sh` now uses a secure timestamp and hardened
runtime on every nested Mach-O and the app when a Developer ID Application
identity is selected; the development-signing path remains available. The full
new build is waiting for macOS Keychain approval before signing can finish.
Notarization and actual installation remain unqualified. No unsigned preview
was promoted to a release or used to replace the working app.


The full Developer ID Application build and Developer ID Installer package now
both pass signature validation, including a secure timestamp and hardened runtime.
The package remains a private candidate. The expected PedalBridge notarization
Keychain profile is absent; notarization credentials/setup and fresh-install
acceptance are still required before public release. Signing keys/certificates
are private build-machine state and are not included in source or installers.
