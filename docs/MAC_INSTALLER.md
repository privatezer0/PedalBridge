# Mac installer — PedalBridge 0.5.3 (27)

The Mac package is signed with Developer ID Installer. Its full application uses
Developer ID Application signing, hardened runtime and secure timestamps. Apple
accepted notarization; the package's ticket is stapled and Gatekeeper accepts it
as **Notarized Developer ID**. It targets Apple silicon and macOS 14 or later.

Open the package and follow the Welcome, License and Installation screens. It
puts PedalBridge in Applications, then explains how to connect your pedal and
select the Mac from the tablet. It cannot relocate the application onto a copy
on a backup/build volume. No installer script starts a root service or changes
your studio audio, Wi-Fi, presets or existing helper settings.

On first launch the app starts its helper and shows a three-screen guide:
connect your pedal, allow Bluetooth, then choose the Mac from QCPad/StadiumPad.
The guide can be reopened with **Setup guide**. Ordinary later launches remember
completion and do not show it again. The app must remain open while in use.

Validated: complete helper tests; actual three-screen guide and reopening in the
non-connecting preview; signed application; expanded package target and absence
of relocation; Apple notarization acceptance; stapling validation; Gatekeeper
installer acceptance. A separate clean physical Mac install/permission/tablet
connection remains an acceptance check, not a result implied by notarization.
The previously qualified owner app/settings were preserved during packaging.

## Rebuild

Use `scripts/build_mac.sh` with your own Developer ID Application identity.
`scripts/package_mac_installer.py` accepts an isolated app/output path and your
Developer ID Installer identity. `--notary-profile` uses an existing Keychain
profile for submission and stapling. Credentials/private keys are never included
in the app, package, image or repository. An unsigned preview remains explicitly
local and must not be promoted to distribution.

The final compatibility audit checks every nested Mach-O against the advertised
macOS minimum, including the rebuilt MIDI extension. All target macOS14 or earlier.
Builds25/26 were private intermediate candidates and must not be distributed.
Use MACOSX_DEPLOYMENT_TARGET=14.0 when installing native build dependencies.
