## Matrix performance update — 1.0.1 (December 2, 2026)

StadiumPad's mixer now uses a persistent typed `matrix-control` stream for the
lifetime of its window. Device/lease/generation and MIDI routes are established
at opening. The Pi opens its ALSA MIDI output once and sends subsequent fader,
pan, mute, solo and panel commands directly. There are no native settings reads,
USB enumeration, port opens, or per-message acknowledgement round trips on this
Linux send path. Closing the window closes the stream and MIDI port; the Hybrid
editor lease remains separate. A lost lease/target, malformed command or failed
send stops the stream. Nothing is replayed. Existing clients retain their legacy
`matrix` request behavior and QCPad is unchanged.

This follows the owner's explicit December 2 direction: validate communication
once, send MIDI immediately while the mixer is open, and close it on dismissal.
Changing MIDI assignments while open requires reopening the mixer. Live feedback
is asynchronous, not a prerequisite for the next send. Stream/adapter tests and
an actual Swift-client/TLS-helper synthetic burst/close/reopen check passed;
physical iPad/Pi audible timing is not established by these tests.

Installed on the owner Pi with pairing/configuration hashes unchanged. The
three-file updater supports the exact 0.5.4 and 1.0.0 baselines; the owner card
was still 0.5.4. Its temporary maintenance login was removed afterward.
StadiumPad 1.2.3 (71) was installed on the Pro over USB. Both update installers
were SHA-256 verified in the two normal Latest Version mirrors.

# PedalBridge 1.0

Free, open source tablet control for Quad Cortex and Helix Stadium through a Mac
or Raspberry Pi. Choose the nearby bridge in QCPad or StadiumPad; no account or
manual pairing code is needed. Plug the pedal into the bridge by USB. Stadium
can also use its supported Wi-Fi route; Matrix Mixer requires USB.

## Install

- **Mac:** open the signed, notarized `PedalBridge-Mac-1.0.0-build28-arm64.pkg`,
  then launch PedalBridge from Applications. Requires Apple silicon and macOS 14+.
  [Mac setup](docs/MAC_INSTALLER.md).
- **Raspberry Pi 5:** write `PedalBridge-Pi-1.0.0.img.gz` using Raspberry Pi Imager,
  leave verification enabled, insert the card and power on. Find it from your
  tablet and set its name and optional Wi-Fi in PedalBridge settings.
  [Illustrated card instructions](docs/PI_IMAGE_CARD_GUIDE.md).
- **Existing 64-bit Raspberry Pi OS:** extract `PedalBridge-Pi-Setup.zip`, open
  the PedalBridge folder and run `sudo bash install.sh`.
  [Software-only setup](docs/PI_SETUP.md).

The owner accepted Mac and Pi as version 1.0. The image uses the tested 0.5.4
appliance with only version metadata updated; no transport, pedal or startup
behavior changed. One independent fresh flash connected and loaded live controls
on iPad Pro, A16 iPad and Android. The repeat owner flash also found the Pi on all three tablets.
No home Wi-Fi, account, shared SSH password or private key is included.
SSH is enabled on Ethernet; create your own login from tablet setup if desired.
Pi Zero 2 hardware qualification remains separate.
[Release record](docs/RELEASE_1_0.md).

## Windows beta build

A separate Windows x64 beta installer has passed native build/install checks and awaits physical testing. It uses
local network tablet connections; Bluetooth is not included. Mac/Pi releases and
iOS/Android builds remain unchanged. [Windows setup and test checklist](docs/WINDOWS_SETUP.md).

## 0.5.3 — signed Mac installer and guided setup

For Raspberry Pi, use official Raspberry Pi OS Lite (64-bit), copy the guided
installer ZIP to the Pi and run `sudo bash install.sh`. It asks for a device name
and home Wi-Fi. [Simple Pi setup instructions](docs/PI_SETUP.md).
The custom SD-image prototype is not a public release.
[Custom-image card-writing guide](docs/PI_IMAGE_CARD_GUIDE.md) (test candidate).

The [Mac installer](https://github.com/privatezer0/PedalBridge/releases/tag/v0.5.3)
is Developer ID signed, Apple-notarized and stapled, for Apple silicon Macs running
macOS 14 or later. Its short setup guide appears once and can be reopened.
See [Quick start](docs/QUICK_START.md) and [installer checks](docs/MAC_INSTALLER.md).
The Pi uses stock Raspberry Pi OS plus the guided software installer. First boot
and radio/USB checks on the physical Pi remain separate from installer checks.
Android remains beta.

##0.5.1 — Official editor priority on Mac

Mac PedalBridge releases the matching pedal while the official Helix Stadium or
Cortex Control app is running locally. The other pedal remains independent.
Updated tablet clients explain the disconnect and offer manual reconnect.
A Pi cannot detect a Mac application on a different host; generic failures are
reported conditionally.231tests pass. Mac app and existing Pi worker updated;
both physical pedals remain USB-connected to Pi. No studio audio/tone/network
settings changed. Existing stock Pi OS and independent DHCP preserved.

## PedalBridge0.5.0

QCPad preset history now includes structural edits with complete private
before/after state and readback, without a64-edit cutoff. Requires QCPad0.13.0
for the matching platform release. Globals/library-file operations and2-Track
are outside preset history. See docs/VALIDATION.md for hardware checks and limits.

## Public downloads and platform delivery

The repository is now public. See [platform delivery receipts](docs/PLATFORM_DELIVERY.md)
for Mac/Android or Mac/Pi downloads, checksums and actual qualification limits.

## PedalBridge0.4.12(17) — public Mac/Pi installation and preset notes

Free and open source (MIT). Mac and Raspberry Pi installer downloads are provided
through GitHub Releases. See [installation instructions](docs/INSTALL.md). The Pi
package installs on an already working 64-bit Raspberry Pi OS; it does not flash
storage, replace SSH logins or include developer accounts. New hotspot credentials
are generated on the destination Pi; existing Wi-Fi and helper identity are kept.
No account, Codex login, token, private key or saved runtime config is bundled.

QCPad preset exports now include an informational Capture/IR dependency note with
readable names, exact reference IDs and block/slot locations across scenes. The
note is included in the portable file and supplied to tablet/desktop hosts for a
sidecar export. Audio is not bundled; pedal-only IR/Capture downloads remain
unavailable. Native write/readback behavior is unchanged.

211 helper tests and the signed Mac build pass. The new generic Pi install script
is syntax/guard tested; installation on a fresh physical Pi is still pending. The
owner's running Pi, pedal state and studio audio were not changed for this work.
The Windows helper remains planned, not included in this release.

## PedalBridge0.4.11(16) / QCPad0.10.0(29) — local IR WAV import and retained-original export

Local Librarian → IR library now imports mono48kHz WAVs (PCM8/16/24/32 or
float32, up to512KiB). Preview explicitly describes1024-sample trim/padding.
No resampling/normalization; reject unsupported channels/rates, malformed audio,
nonfinite/out-of-range samples, silent processed window and duplicate name/audio.
Checksummed ordered bounded staging, device scope and single-use previews precede
one request-correlated native CREATE. Fresh listing readback protects every prior
IR record and the current live tone. A missing acknowledgement triggers only reads,
never a repeated CREATE. The native processed-audio key permits duplicate protection
before sending; the exact source is retained privately before that one write.

**Export original WAV** writes the byte-identical retained QCPad import to Files
or Share/AirDrop. It is scoped to the helper and physical pedal, key and name, with
SHA256 integrity checks. Existing pedal-only IRs have export disabled: targeted
READs of the successful official test IR returned metadata, no audio payload.
This is not a general pedal WAV extractor. Other sample rates/stereo conversion,
Cortex Cloud and Capture recording are outside this increment. See
[IR file format, limitations and transfer evidence](https://github.com/privatezer0/QCPad/blob/main/docs/IR_FILES.md).

Observed official Cortex Control4.1.0 → CorOS4.1.1 synthetic import established the
actual float32 WAV envelope (including JUCE's unusual RIFF size),1024 samples and
native key derivation. Only a private debug copy was instrumented temporarily;
installed official app and its byte-identical settings, OS protections and audio
routing remained unchanged. Proxy/third-party executable/raw traces stay private.

Native QCPad imports and exact original exports passed; duplicate waveform under
another name rejected before overwrite. Regression checks on newly verified empty
spares passed bypass undo/redo, isolated numeric undo, Scene/EXP/copy, bypass follows
Scenes, occupied swaps, actual Lite IR Loader assignment, deep clipboard, matching
version downloaded Capture loads and individual preset export/decode. EQ/I/O/MIDI
controls and stopped Looper runtime were read back unchanged; only storage usage
telemetry differs while test IRs exist. Complete original tone and other saved
preset listings/Capture libraries were restored; exact own spares removed.

Regression boundaries: full IR Loader insertion on the original dense row was
safely refused by the QC; a Lite loader on the other DSP row succeeded. One rapid
mixed-history numeric undo check did not confirm and was stopped without replay;
scoped bypass/MIX undo checks after a fresh own-spare recall passed. This does not
qualify arbitrary native history grouping. Full-row browser automation remains in
the suite; this increment's live swap used occupied positions rather than a newly
filled8-block row.2-Track remains disabled; direct-iPad/Mac USB and physical
expression calibration are not newly qualified by Pi/BLE regression results.

123QCPad and209helper Python tests pass. Existing complete browser regression and
new IR preview/chunk/import/source-export gating/Files/Share checks pass at both
1024×768 and1366×999. Actual iPad and final installer delivery are recorded below.

Final hardware restoration independently passed: all four exact generated test
IRs were deleted once with native confirmation, restoring the original empty
loadable IR library. Original Capture/Downloads records, complete live tone,
EQ/I/O/MIDI controls and stopped Looper state match the private starting snapshots;
only own spare entries were removed. No owner files or studio settings changed.

After the owner unlocked iPad Pro, actual build29 WAV tests passed over BLE→Pi→
QC USB: native source reader, preview/chunks/import/library readback, exact original
export/native checksum+byte comparison, unchanged complete live-tone SHA,1366px
layout, system WAV import/export picker presentation, picker checksum and Share
sheet presentation. Tests exercised native delegate/file code and DOM/API controls;
external provider/AirDrop receipt and physical finger gestures are not claimed.

The first actual-iPad attempt exposed root-owned test archive directories created
by the privileged native probes, so source retention was denied BEFORE CREATE.
Only the generated private IR Sources tree ownership was corrected to the normal
helper service user, preserving0700 directories/0600 files. Retest passed under
the actual service identity. Future probes must use that identity or isolated
archives instead of creating root-owned state in the service's runtime cache.


## PedalBridge 0.4.10 (15) / QCPad 0.9.1 (28) — grid gestures and complete local Capture list

Tap an occupied block to show controls/model browser; tap it again to close both.
The browser collapses with no selection. Every empty grid position has a visible
square and plus affordance. Empty touches freeze grid replacement until release.
The category control is a back arrow when viewing models, returning to effect
types. Long-press opens Delete/Replace; moving the same held finger dismisses the
menu and starts drag, including after the menu appears. Fresh preset/scene/model/
connection scope prevents a stale menu from editing a different block. The model
name remains a heading; the owner cancelled the proposed title-click selector.

Save now uses a larger original disk SVG. Directory selection returns to Grid
only after the requested preset is confirmed; rejection/cancel leaves Directory.
Capture models are listed directly in the left browser with search and incremental
scroll loading, rather than only a selected name/Browse shortcut. Existing capture
library/folder tools remain accessible. Changing effect type or Capture generation
uses native model placement followed by checked Capture assignment, with fresh
wire context and an explicit partial-failure message if the second step fails.
No automatic save/uncertain retry. Same-generation loads retain controls.

**Missing downloaded Captures fixed.** The local `cloud-2-1` folder identifies
itself as downloads=true, cloud=false: it contains already-downloaded device files.
Read it without account/HTTP/cloud calls and join by native key with the normal
library. The observed2063+24 records contain one shared key:2086 unique captures.
Downloads also has its own library filter/folder. Downloaded-folder write tools
remain disabled; use Cortex Control for organizing that protected source. Local
user-folder copy/move guards compare the complete combined asset metadata.

Native check: a newly verified empty spare slot, private original tone/settings
backup, an existing downloaded Capture loaded/read back. Original local and
Downloaded records, saved preset listing, complete original tone and stopped
Looper state restored; only own spare removed. No globals/audio routing changed.
115QCPad/201helper Python tests pass. Browser checks cover back/toggle/empty cells,
long hold→drag, Delete/Replace, capture generation wire context, scrolling/search,
Directory success/failure, and both tablet sizes. See final device/delivery record.

Actual build28 iPad Pro checks passed over BLE→Pi→QC USB: browser/control toggle,
menu fit and category navigation, back arrow, larger disk and inline Capture list
with24 Downloads. Complete live preset export SHA remained unchanged. These were
on-device DOM/API checks; physical pointer/hold/drag were browser-automated at two
sizes. New native DSP writes were separately confined to the fresh spare above.

**IR import/export remains in progress and unavailable.** The current UI work was
owner steering during the IR task. Temporary official-editor tracing tools are
private research only; no successful IR transfer is claimed.2-Track stays disabled.

## PedalBridge 0.4.9 (14) / QCPad 0.9.0 (27) — existing Capture library tools

**No capture recording or Cortex Cloud integration.** Browse the captures already
on the pedal from Local Librarian → Neural Captures or the selected Capture model
browser. Search names/authors; filter V1/V2, instrument and read-only/user entries.
Results are bounded to 48 rows per page rather than returning thousands over BLE.
User-folder key-only references are joined to the root catalog for names/details,
without rewriting their native reference records. The separate typed capture reader fixes the old preset-only 256-slot reader and
the old string argument passed to `set_capture`.

Browse native Capture folders, create folders inside My Captures, copy existing
capture references to user folders and move references between user folders.
Native numeric folder IDs are validated by their freshly read ancestry: IR and
Capture folders share the same ID namespace, so type 2 alone proves nothing.
Factory folders are never moved or modified. Exact fresh key/name identities,
duplicate destinations and complete metadata sets (excluding folder-local index)
are checked. No capture audio is recorded, uploaded, overwritten or deleted.
Moves change native folder membership, not the audio/model data used by presets.

Load an existing capture into an empty cell or a matching V1/V2 Capture block.
Occupied effects and other Capture versions are protected. Native loading resets
controls, even when a complete model is rewritten with the same file reference.
Load that reference once, then restore numeric/Scene/EXP data and bypass using an
indexed partial model with no hash/reference. Confirm the complete resulting
model and all other models/bypass; an uncertain write is never replayed.

**IR import/export remains unavailable.** The library on this unit is empty.
Four bounded synthetic import probes (WAV shapes, the desktop's apparent raw
float stage and a root-library target) did not create a confirmed IR. No existing IR/capture file was
replaced or removed. Inspection of the installed Cortex Control 4.1.0 and upstream
protocol notes is research, not successful transfer qualification. Do not enable
an Import/Export button or call a metadata manifest an exported IR. Native IR
browsing/assignment remains as before, with assignment hardware qualification
still pending actual loadable IR content. 2-Track remains disabled.

Native CorOS 4.1.1/Pi checks: new empty preset only; V1 and V2 add/change, non-default
controls and complete Scene bypass preserved; new user folder and native reference
copy/move/return confirmed. Original My Captures metadata and all 2,063 root records
are protected; the full original tone and stopped 7,328-frame Looper X state/history
are restored/read back independently. No global audio/routing changes.
114 QCPad and 200 helper Python tests plus the complete two-size browser suite pass.
Actual iPad Pro build 27 DEBUG DOM/API checks over BLE→Pi→USB pass: existing V1
load/visible control preservation; native My Captures browser; copied-reference
move there/back; 1366 px layout with no horizontal overflow. These are actual device
API/DOM checks, not a physical finger gesture test. Native V2 qualification is
separately recorded above. Foreground screen-awake policy remains enabled.
Independent final readback confirmed all original Capture records and saved
preset listings, original live tone, stopped Looper runtime/history and Favorites.
Only the new spare and three generated test folders/references were removed.
Direct iPad USB and Mac QC USB hardware are not newly qualified by this work.

PedalBridge0.4.3(8) includes QCPad's checked edit history, scene/expression controls,
row gate/output/splitter/mixer editing, Global EQ and physical I/O controls. Actual hardware qualification
uses the Pi USB route; Mac packaging is signed and startup-checked, with hardware
routing qualification documented separately. No Cortex Cloud/account services.
See docs/VALIDATION.md for current results and limits.

# PedalBridge

![PedalBridge](assets/brand/pedalbridge-logo.svg)

Keep your tablet wireless while your pedal stays connected to a Mac or Raspberry Pi.
PedalBridge is a local helper for **StadiumPad and QCPad**. Current Mac/Pi appliance version: **0.4.1**.

## Owner Bluetooth appliance — 0.4 development

StadiumPad now discovers nearby **Mac/Pi PedalBridge helpers over Bluetooth**.
Choose a helper in the app: no account, pairing link, QR scan or code. Tablets
keep their home Wi-Fi connection. Each app stores its own helper independently;
StadiumPad and QCPad may ultimately use separate helpers. QCPad's Bluetooth client
is deferred while StadiumPad is qualified first.

Stadium connects to the helper through verified USB first, then a unique matching
Wi-Fi target. USB discovery does not require the saved Wi-Fi address to respond.
Matrix stays unavailable without the matching physical USB network/MIDI device.
Quad Cortex still requires USB to its helper; it has no claimed Wi-Fi editor path.

The dedicated **PedalBridge** settings tab shows pedal state and upstream route.
Pi controls include Wi-Fi scanning/joining, troubleshooting web on/off and restarting
only the helper worker. Mac networking remains in macOS Settings. The Pi's web
socket is disabled at boot; SSH and the owner's isolated Ethernet DHCP are unchanged.

Bluetooth uses Core Bluetooth/Android BLE and Linux BlueZ credit-based L2CAP. One
physical link multiplexes independent editor streams; bounded raw-DEFLATE frames
reduce large state transfers while small controls remain plain. Native preset
bytes, transaction/readback and no-replay guards are unchanged. Bluetooth also uses
2.4 GHz: it is not a guarantee against interference or faster than good Wi-Fi.

StadiumPad offers **Full PedalBridge** (all native editor traffic through the helper)
and **Hybrid** (direct Stadium Wi-Fi editing; Bluetooth-to-helper USB Matrix only).
Hybrid falls back to Full PedalBridge when direct Wi-Fi cannot reach the same pedal.
Full PedalBridge never silently uses direct Wi-Fi. Both modes remember the helper.

Actual iPad/Pi USB and iPad/Mac Wi-Fi read-only Bluetooth checks pass, including
Pi worker restart/reconnect. Hybrid direct Wi-Fi plus a Pi USB Matrix lease and
simulated direct-Wi-Fi-unavailable fallback pass. Matrix lease acceptance is not
a claim that every mixer write was retested. No saved tones or mixer values were
changed in these transport checks. Physical Android Bluetooth testing remains
pending; emulator/build checks do not qualify a tablet radio.

On the dedicated Pi, disable BlueZ reverse GATT discovery and automatic WirePlumber
Bluetooth MIDI; otherwise protected iPad services trigger repeated system pairing
requests unrelated to the helper's control service. See docs/ARCHITECTURE.md.
The official power supply now boots the helper/USB/Bluetooth/home Wi-Fi normally,
with no recorded undervoltage on that boot. Existing SD filesystem checksum damage
remains unresolved; this update does not reflash or repair mounted filesystems.

## Quad Cortex — 0.2.1 (4)

Connect one Quad Cortex to the Mac by USB and close Cortex Control. Opening
PedalBridge automatically starts both adapters; QC needs no hostname. Paste the
same private pairing link into QCPad0.3 or later. StadiumPad and QCPad use separate
single-tablet editor leases. No USB cable or driver is needed on the tablet.

QC supports the existing QCPad grid/model/parameter/scenes/directory/Gig View
operations through a serialized server-side engine. A unique physical QC HID
interface, device/generation and fresh edit context are checked. Native live
backups precede edits. Uncertain writes block further edits until explicit Refresh;
no commands replay on reconnection. Tuner/tap use a separate identity-checked Mac
USB MIDI helper and actual pedal USB MIDI settings. No audio routing changes.

Real CorOS4.1.1 and physical iPad Pro pinned-TLS connection pass. Owner-authorized
new-spare tests confirm block movement in both directions, a parameter change,
native mode readback and exact saved-spare restoration. Existing presets were not
overwritten. 23 synthetic tests pass. See docs/VALIDATION.md for scoped evidence.
QCPad0.3.1(13) adds touch fixes, separate modes and edited-block follow; pure pedal
UI-selection mirroring remains unresolved. Gig/tuner sends succeeded but their
pedal display state was not independently read back. Other firmware stays disabled.
Pi/AP and Linux performance MIDI are not hardware-qualified.

## Historical first Stadium milestone — 0.1.0

- Native Mac app with Stadium discovery, USB / Wi-Fi / Automatic route selection,
  live connection and Matrix availability, and private QR/link pairing.
- Encrypted, certificate-pinned tablet connection. Pair once in StadiumPad's
  **PedalBridge** connection mode on iPad or Android.
- Stadium's existing editor streams pass through unchanged, retaining StadiumPad's
  typed operations, native backup/readback and no-uncertain-write-retry behavior.
- A single tablet editor owns the helper's pedal connection at a time. Disconnect
  that tablet before using another. A lost stream or changed target closes the lease.
- Matrix MIDI uses the Stadium connected physically to the helper. Its USB network
  identity and USB MIDI serial are checked against the same physical device. A
  matching name alone is insufficient. USB loss disables Matrix.
- No cloud account, audio capture/routing, system input gain change, firmware update
  or automatic preset edit/save. Existing clone-file companion remains separate.

The USB network and MIDI serials use different representations; the helper verifies
both through the physical USB network interface instead of assuming their hashes
are equal. In Automatic mode, choose the Stadium's Wi-Fi address as the configured
fallback; the helper prefers its verified USB peer when present. A route change
closes the old tablet session: reconnect rather than replay an uncertain command.
Forced USB never falls back to Wi-Fi. A Wi-Fi-only pedal connection supports the
editor but has no Matrix MIDI capability.

### Use it

1. Run PedalBridge on your Mac, enable Stadium Remote Access, and choose your Stadium.
2. Connect Stadium to the **Mac** by USB for Matrix control; your tablet needs no pedal cable.
3. The bridge starts automatically. In updated StadiumPad choose PedalBridge and scan the private
   QR code with the tablet camera, or paste its pairing link.
4. Connect. You can charge the tablet separately or use it unplugged.

Leave the helper running. To revoke old tablet access, stop the bridge, click
Reset Tablet Pairing, restart and pair your tablets again. Treat the QR/link as a
private credential. Do not post it or expose the listener through port forwarding.

## Historical Stadium validation at first milestone

Implemented and tested on the studio Mac: signed standalone app, real Stadium
USB network discovery and identity, USB MIDI identity binding, ten relay/auth/lease
and Matrix-mapping tests, and repeated read-only native Swift sessions through TLS.
Android's native client in an isolated tablet emulator read the real Stadium and
its three Matrix outputs through the helper. The physical iPad Pro read the real
preset/live events through the Mac app and reports its Matrix popup ready while
local Stadium USB MIDI is absent. No presets or mixer levels were changed for these
checks. **Actual bridged Matrix writes/restoration and Android physical tablets
remain to be qualified.** Android retains its existing editor feature coverage;
it does not yet have the iPad's complete Matrix/Global EQ/Command Center UI.

Current StadiumPad Android1.2 work separately qualified bounded real helper
Matrix pan/Mute/Solo and Command Center spare checks; see StadiumPad's validation
for exact coverage and its unresolved USB EQ confirmation. Those results do not
qualify QC writes.

## Raspberry Pi 5 appliance — 0.3.0 development

A preinstalled Pi OS Lite 64-bit image now includes automatic PedalBridge startup,
SSH key access, a private portable hotspot, authenticated Cockpit dashboard/browser
terminal and official ARM64 Codex CLI. Tablet discovery finds the helper; pairing
still needs its private link once. See [Pi setup/build/qualification](docs/RASPBERRY_PI.md).
The image boots and its services/dashboard/shell are tested in an ARM64 VM. Actual
Pi 5 Wi-Fi, pedal USB, Matrix and Linux QC MIDI remain hardware-unqualified until
the owner's Pi arrives. This is a private per-unit image, not a public credentialed download.

## Develop

Python 3.11+; macOS 14+ for the Mac app. Work and builds belong on an external drive.

```sh
python3 -m venv work/venv
work/venv/bin/pip install -r requirements.txt
swiftc mac/MIDI.swift -o work/pedalbridge-midi
work/venv/bin/python -m unittest discover -s tests -v
work/venv/bin/python -m pedalbridge --discover
# Choose a discovered address; secrets remain in this private state directory.
work/venv/bin/python -m pedalbridge --stadium-host YOUR_STADIUM_HOST --route automatic --midi-helper "$PWD/work/pedalbridge-midi"
work/venv/bin/pip install pyinstaller
CODE_SIGN_IDENTITY='Apple Development' scripts/build_mac.sh
```

Source credits: [Acknowledgments](ACKNOWLEDGMENTS.md). This independent tool is not
an official Line 6/Neural DSP product and is not endorsed by either company.

### Automatic Stadium connection

Opening the Mac app automatically starts the helper, its Quad Cortex USB adapter, and the last saved Stadium connection. If no Stadium has been saved, QC can still connect. Stop Bridge, use Find Stadium to choose a unique result or enter an address, then restart to configure Stadium. Reopening the window does not override a deliberate Stop Bridge. If the saved pedal is offline, the running helper waits and retries its connection health checks without replaying commands.


## Public beta acceptance

Use the [beta acceptance checklist](docs/BETA_ACCEPTANCE.md) to record current-build
results for each supported platform and connection. Not run and Blocked remain open;
previous builds do not automatically qualify a release candidate.
