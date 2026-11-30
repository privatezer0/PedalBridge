## Generic Stadium editor recovery — Mac0.5.2(23)

Confirmed editor handoff now uses generic other-editor instructions with explicit
OK reconnect. The officialEditor status is an explicit state flag, independent
of display wording, so clients retain their interruption handling.249 helper tests
pass, including release/no-probe and fresh identity after the editor closes.
This wording update has not yet received a new physical Stadium handoff check.

## Mac USB coexistence —0.5.2(22), November28,2026

Mac PedalBridge yields its exclusive QC HID connection while a direct QCPad worker
holds the per-user advisory intent lock. Stadium stays running. Lock presence alone
is insufficient; kernel-held ownership is required, and exit/crash releases it.
Queued writes are rejected during ownership change, never replayed. Cleanup waits
for an in-flight transaction and closes HID on its owning worker. Main-thread HID
enumeration keeps the macOS HID runtime alive through worker shutdown.

249 helper tests and169 QCPad Python tests pass. Actual Mac QCPad45 direct USB,
spare controls/structural edits and restoration passed with the helper running;
Stadium remained online while QC yielded. Actual official-editor takeover and
explicit OK reconnect also passed. Existing presets and unsaved tone restored.
This Mac fix is not a new Pi deployment or proof of all Bluetooth routes. The
owner full iPad app remains intact; complete beta checklist gates remain open.

## Official-editor lifecycle follow-up — November28,2026

233Python tests pass. New regressions exercise active QC handle close before pause,
no reconnect while official editor is open, fresh read-only reconnect afterward,
and Stadium's changed generation/fresh identity probe when the official editor
closes. All use synthetic transports; no real tone/library/global writes.
Physical iPad controls and official Cortex Control USB handoff remain pending:
iPad is currently on Mac network pairing; QC USB is on Pi, not the official Mac
editor host. A compiled local gesture harness is not a physical gesture pass.
No runtime/source behavior changed, so installed0.5.1 and current installers stay.

## Official Mac editor priority —0.5.1

Mac PedalBridge yields only the affected pedal while Helix Stadium or Cortex Control
is running locally. Stadium streams/Matrix leases close on target-generation change;
QC native session closes and queued writes reject. Independent other-pedal access
remains available. No app is killed, no audio/settings modified. Process inspection
uses executable paths only. Pi cannot identify an official editor on another host;
clients explain unexpected failures conditionally and require manual reconnect.

## Complete QCPad preset history — PedalBridge0.5.0, November28,2026

The shared editor now journals complete private before/after preset states,
including structural edits.94 mixed hardware edits passed full native semantic
Undo/Redo and re-Undo readback on a new spare; new-edit branching and save/load
boundaries passed. Capture deletion/replacement restored adjusted settings without
changing library files. Actual Android host over Bluetooth passed delayed
Undo/Redo and full-row exchange restoration. These are native transport tests,
not automated finger-gesture evidence. Preserve exact device/context, private
backup, no-replay and complete readback guards. Missing Capture references and
hidden2-Track are refused before destructive restoration. Globals/library file
operations are outside preset history. Clean offline restarts conservatively
establish a new boundary; matching dirty journals can be restored.

Additional native qualification passed gate/output/splitter/mixer, scene-following
bypass, expression bypass, stomp label/momentary/unassign, time signature and beat
accents. Splitter controls require measured native address setters; tempo signature
must precede restoration of all beat accents. The94-edit full mixed regression
passed again after both corrections.146QCPad/228helper Python tests pass.

## Android Bluetooth hardware checks - November27,2026

PedalBridge0.4.13(18): actual TCL Android read checks passed. Normal
OS Bluetooth enable/nearby permission dialogs were used. Discovery now advertises
BlueZ Discoverable; Android retains its high-priority GATT link with editor streams.
No benchmarked edit-latency improvement is claimed. Saved Mac-helper route read a
live Stadium Wi-Fi snapshot and correctly reported Matrix unavailable. A separate
explicit read-only probe against the known Pi identity read39blocks, three Matrix
outputs and verified USB availability while iPad QCPad retained QC's independent
lease. Saved production helper choice remained unchanged. Different tablets can
control different pedals on one Pi; one editor per pedal remains enforced.

No pedal writes or preset recalls in this increment. Full original unsaved QC tone
(all15effects/settings) matched the private baseline. Direct Android USB and full
physical touch/write acceptance remain pending. QCPad's safe history64-entry cap
was removed with100-step regression; all-operation save/load history remains
unfinished. A helper import-path deployment regression was corrected and a clean
vendored-engine import regression added. Mac/Pi startup and packaging are checked
separately from fresh-Pi installation, which remains unqualified.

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


Delivery0.10.0(29): final signed build installed; actual iPad WAV/Files/Share
checks passed after unlock and test-cache ownership correction. Pi source hashes match all five
updated helper modules and service is active; temporary trace unit inactive.
Mac0.4.11(16) signed, frozen-module/source comparisons and startup smoke passed.
Archives verified and complete SHA256 readbacks passed in both Latest Version
folders before superseded affected installers were retired:
- QCPad-iPad-0.10.0-build29-development.ipa: `788e02a3adb58e4c9952286bc8492efbbf9784d1c913e28768513f26c55b3434`
- PedalBridge-Mac-0.4.11.zip: `9f8041a0f230c1ba54a0fbfe12fab5b5a85b5fde90d4f850bf73744e845ff4a1`
No raw owner records, captured traffic, third-party debug executable or installers
are committed. The installed official editor settings compare byte-identically.


Final post-unlock receipt: actual iPad Pro reports build29 connected, idle timer
prevention enabled,1366px viewport/body without overflow. Normal launch restored
after the automated tests. Independent native cleanup/readback passed afterwards:
all four generated IRs across the tests are removed, original empty IR library,
original Capture/Downloads, complete tone and EQ/I/O/MIDI/stopped Looper preserved.
The signed Mac archive was refreshed only for the completed validation README;
code/build versions are unchanged. Both installer mirrors were fully SHA256-verified.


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

## QC preset rename and bulk librarian — helper0.4.8(13)

Single native rename sends the complete fresh ProductData with only name changed,
then checks metadata/instrument/other listings and automatic Favorites references.
Bulk Preview/State/Cancel are typed read-only actions; Step is a protected write.
One ordered consumed-before-send step per request, connection-local ten-minute token,
full plan source/destination validation and fresh entry/live-tone identity per step.
32-item maximum, no overwrite, no automatic rollback or replay, explicit partial
completion and cancellation after the in-flight action. Stored copy uses qualified
full payload imports and explicit dirty discard. Factory/current loaded rename,
move/delete protected; existing library safeguards remain.107QCPad/193helper Python
and full browser/two tablet sizes pass. Native newly empty two-spare tests passed
all bulk actions, full copied content/tags, Favorites rename and restoration with
exact original tone/Looper state unchanged. See QCPad TESTING final iPad evidence.
2Track remains disabled; no cloud/firmware/studio audio/network or Pi repair changes.

### Final physical iPad/delivery checkpoint — 2026-11-27

Signed0.8.0(26) installed. Actual iPad DOM controls→BLE/Pi/QC passed single stored
rename/back, checkbox selection/two-item prefix rename/preview/ordered confirmation,
find-replace restoration and closing Delete preview with zero deletions. Native
independent readback then verified BOTH whole source presets and instrument tags,
deleted ONLY the exact two own source spares, and confirmed all original saved
entries, original whole live tone, empty Favorites and exact stopped Looper runtime
unchanged. Existing own empty lab remains empty; no new lab this increment.
No physical-touch XCTest or original empty-buffer restoration is claimed: own
prior test loop remains stopped7328frames/history5 with modifiers off.

107QCPad/193helper Python,14pure-protobuf batch tests and full browser suite pass.
Synthetic held-response Stop confirms only the in-flight step completes; uncertain
second-step failure retains the first confirmed result without replay. Actual
native two-item rename/favorite/rename-back/unfavorite/copy/move/delete all pass,
including full copied content and instrument1/2. Metadata/favorite-reference rename
uses the measured complete fresh ProductData update; no arbitrary path/message API.
Browser1024×768 screenshot inspected: library dialog596.9px high, no horizontal or
outer vertical overflow; preset list scrolls internally. Normal actual Pro launch
connected/awake1366×999 with body matching viewport. Embedded web/engine bytes,
changed deployed Pi hashes and frozen Mac code match final source. Signed Mac
0.4.8(13) and extracted ZIP signature/startup smoke pass; no actual Mac QC USB test.
No cloud/TestFlight, studio audio/network/firmware/Pi repairs or stopped DHCP.
Both Latest Version mirrors full SHA256-readback verified:

- QCPad-iPad-0.8.0-build26-development.ipa: 22568140 bytes; `a5b2183fad078681b108d64b1c4529a52f0cece3cac2c1dcc1ab8c8f5c3b3d95`.
- PedalBridge-Mac-0.4.8.zip: 21688139 bytes; `142a120a7926de3b45a8c180a58e1de8e88cb0042df565e863ffe8414d19f696`.


## QC librarian copy/cross-setlist move — helper0.4.7(12)

Typed libraryCopy reuses full native payload import after explicit saved-source
recall, dirty-tone protection, exact source entry, empty/name destination checks
and complete content/list/instrument confirmation. No raw filesystem API, no
upstream recall/read_preset convenience method or silent metadata-losing Save As.
Cross-setlist libraryMove preserves the loaded tone, rejects current loaded item,
factory/occupied/duplicate destinations, sends one native MOVE, and verifies source
and destination other-entry listings and moved instrument. Unknown outcomes block
further writes through the existing adapter; no replay.93QCPad/179helper Python
and full browser pass. Native own empty spares copy/open/move/return/full content
and exact original tone/Looper runtime preservation passed.2Track stays disabled;
empty-setlist deletion remains unqualified. See QCPad TESTING final iPad checkpoint.

### Final iPad/install checkpoint — 2026-11-27

Signed0.7.1(25) installed on the actual iPad Pro. Actual DOM controls through
BLE/Pi/USB passed saved source copy/open, loaded-item Move protection, Favorites
on/off restoration and empty-slot Move. Independent native readback confirmed the
whole iPad copy fingerprint against the saved source with only its name changed,
instrument1 preserved, then deleted ONLY the two exact own test entries. All other
entries, original full live tone, original empty Favorites list and exact stopped
Looper response were unchanged. No Looper transport writes were sent. The own
empty test setlist remains; its deletion is still disabled/unqualified.

Final normal launch connected/awake,1366×999 body matches viewport. Actual screenshot
inspected: compact Scenes control fully contained in its header. Browser checks
also assert74×26 bounds at1024×768 and1366×999. Source web/embedded engine bytes and
changed Pi module hashes match; frozen Mac engine code matches source. Signed
Mac0.4.7(12) startup smoke passes, not actual Mac QC USB hardware qualification.
93QCPad/179helper Python and full browser suite pass. No physical-touch XCTest,
TestFlight, cloud, studio audio/network/firmware or Pi repair claim. Isolated DHCP
continues. Both Latest Version mirrors full SHA256-readback verified:

- QCPad-iPad-0.7.1-build25-development.ipa: 22558988 bytes; `4892906e13c76c39465d238865b8d461c351d4c157090b33a927464f5c8cca57`.
- PedalBridge-Mac-0.4.7.zip: 21678392 bytes; `a7e9640277dc08c5c249b9425cbc27ee4f3fe697857224b68f5127ba6dcb8f3d`.


## QC 2-Track follow-up — 2026-11-27

Physical read-only native ModelRepo/XML, complete preset/position and exact Looper
runtime checks passed unchanged state. Hidden27002 remains unqualified; official
current device list/manual only list Looper X. Current installed desktop4.1.0 has
normal Looper transport strings and no named two-track route; absence is not proof.
No further hidden-model/parameter/transport writes, test presets or global/audio
changes. Added rejection regressions for generic hidden-block writes, visible
model placement and file import; no new helper binary or native capability claim.
See QCPad docs/TWO_TRACK_INVESTIGATION.md for primary sources and evidence limits.
88QCPad/174helper Python tests pass.
Validated QCPad0.7.0(24)/helper0.4.6(11) remain installed, bridge restarted after
exclusive USB reads; exact own stopped loop runtime preserved7328frames/history5.

## QC Punch / preset files — helper 0.4.6 (11)

Named Punch toggle/release and measured state10→2 passed on a spare. Individual
QCPad preset export/staging/preview/import passed complete native content/list/
instrument readback and source restoration. File CREATE stores and opens the
payload; empty-slot/name/unsaved guards and one-use tokens prevent silent overwrite
or replay. No helper filesystem path or raw message API is exposed.

Hidden 2-Track model27002 is NOT supported: parameter echoes passed but final
runtime inspection found shared Looper X flags/buffer changing independently of
those parameters. Catalog visibility is unchanged; legacy control requests and
generic edits reject before hardware writes. Only read-only unavailable capability
is exposed. See QCPad TESTING for final iPad/package qualification.
No cloud, firmware, studio audio, network or Pi filesystem changes.

### Final delivery qualification — 2026-11-27

85 QCPad / 171 helper Python tests, full browser suite at both tablet sizes,
and seven pure-Python protobuf file tests pass. Actual iPad24 Punch In/Out/Stop
and complete file import/restore passed through BLE/Pi/USB. Final signed build24
Files import delegate/SHA, native Share sheet and export chooser presentation pass;
read-only 2-Track unavailable capability passes. Normal launch connected/awake,
1366×999 body matches viewport,32 grid cells. Source/web bytes match the embedded
bundle; deployed Pi module hashes and frozen Mac engine match final source.
Own unsafe 2-Track prototype was deleted after fresh exact slot/name checks;
other listings and complete original source remained unchanged. Runtime stopped,
7,328frames/history5; One Shot/Half/Reverse off. External Files-provider delivery,
AirDrop receipt and actual Mac USB hardware are not claimed. Signed Mac0.4.6(11)
startup smoke passed. Both Latest Version mirrors fully SHA256-readback verified:

- QCPad-iPad-0.7.0-build24-development.ipa: 22555702 bytes, `6aaed6e12c1194bd2fb45836a4bf7d2c364b81868f01abcddc0f31f27534f85f`.
- PedalBridge-Mac-0.4.6.zip: 21674459 bytes, `99ec303efc9de7e1517e7dd5c4895d4e0476d447f3534c25bc295cc9618df5fb`.

### Final iPad/Pi qualification — 2026-11-27

Installed QCPad0.6.1(23) actual DOM-handler/BLE→Pi→QC Play/Stop, Half Speed restore,
Favorites add/remove/full original list, Recents and IR reads pass;1366/body1366.
Independent native whole spare fingerprint/Favorites count0 and stopped runtime
verified. Short own test loop still retained103808frames/history2, Half/Reverse/
One Shot off; original empty-buffer restoration is NOT claimed. Both installer
mirrors complete SHA verified (QCPad TESTING).75QCPad/161helper/full browser tests
pass. Signed Mac0.4.5(10) smoke passes; no actual Mac USB hardware qualification.

## QC Looper/local-library adapter — Mac0.4.5(10), 2026-11-27

Typed looperState/looperControl, librarySpecial/libraryLocate/libraryFavorite and
irLibrary/irAssign. Named finite MIDI table, exact QC USB ancestry, Linux output
drain before close, native Looper readback with no write replay. Measured active
Duplicate state9 and queued transition, independent progress versus command state.
Three consecutive native Play/Stop cycles passed after drain. Real empty-buffer
arm/cancel, short recording/playback/Reverse/Half/One Shot/Undo/Redo and Duplicate
state checks passed. Exact source/context/preservation tests pass. Native Favorites
add/remove restores original list; Recents/IR reads passed. Actual IR assignment
unqualified: no loadable IR on unit. Punch/2-Track/clear/import/bulk remain separate.
161helper tests pass; signed Mac startup smoke/package module inclusion checked,
not actual Mac USB. See QCPad TESTING for final iPad control-path evidence. Full
spare tone restored, but short own test loop remains STOPPED in volatile memory;
its history did not clear on block removal/recall. No original owner loop existed.
Do not power-cycle hardware or invent Clear. No studio audio/network, firmware,
Pi filesystem repairs or TestFlight work. Isolated DHCP remains.

## QC local performance/library adapter — Mac0.4.4(9), 2026-11-27

Typed blockScene, clipboard/copyBlock/pasteBlock, stompConfig/unassign,
expressionBypass, performanceInfo/tempoParameter/tempoBeat, native local librarian
and owned expression-calibration actions. Full model+bypass Scene update,
empty-only deep model clipboard, no raw payload API/uncertain replay. Native own
new-spare checks and complete restoration passed; setlist create, stored move/
delete passed. Empty-setlist delete unconfirmed and preflight rejected. Capture
clipboard paste blocked pending first-save qualification. Calibration only absent
pedal/simulated full-sweep tests; actual expression travel remains unqualified.
Targeted native folder reads avoid repeated whole-directory floods.145helper tests
pass. Actual iPad22 Scene bypass/clipboard paste and local-panel reads passed over
BLE→Pi→QC; independent full spare readback matched. Pi source hashes match, signed
Mac0.4.4(9) startup smoke passed; actual Mac USB is not claimed. See QCPad TESTING for detailed scope and on-device qualification. Global
metronome mode, Looper and broader library parity are not implied. No new cloud,
firmware, studio audio/network or Pi filesystem repair work. DHCP stays running.

## Physical QC I/O and Mac0.4.3(8) — 2026-11-27

Typed physicalIO/physicalIOSet adds only known port/field/unit combinations. Full
read responses, stable setting signatures, private before-setting snapshots,
independent-port readback and paired-output semantics; no raw proxy or uncertain
retry. Native input/return gain, impedance/type/ground lift, outputs/phones/USB,
USB routes and output linking tests passed and restored complete original settings.
+48V was not activated. Actual iPad handler→BLE→Pi→QC phones attenuation/restoration
passed; independent full tone/Global EQ/I/O readback matched originals.131helper
Python tests pass. Signed Mac0.4.3(8) startup smoke passed; QC hardware route remains
Pi. Full details/limits in QCPad TESTING; no cloud/TestFlight/firmware/audio routing
changes or Pi repairs. Studio settings and isolated DHCP preserved.

## QCPad row controls / Global EQ — 2026-11-27

Typed laneParameter/split/routing and globalEQ/globalEQSet/globalEQBypass operations
share row/topology/EQ signatures, physical/preset/scene checks and no uncertain-write
replay. Native new-spare gate/output/splitter/mixer/destination changes passed and
restored complete effects/settings/assignments/routing. Row Mute did not confirm;
Mute/Solo remain readonly. EQ all field families and both output pairs confirmed;
complete before-settings restored. Match full28-parameter replies to reject sparse
late echoes. Official installed Cortex Control definitions establish conversion
ranges/taper. No cloud API, raw native endpoint or hardware DSP-curve parity claim.
126helper Python tests pass; actual iPad control-path qualification is documented
in QCPad TESTING. Mac0.4.2(7) packages the updated source; Pi is the hardware route.

# QCPad 0.5.0 (19) — local editing foundations, 2026-11-27

Owner authorized implementing the non-cloud parity backlog, testing on newly
verified spares, installing and pushing. Owner subsequently requested unattended
work, foreground screen-awake behavior and private text only for needed physical
steps. Cloud/Cortex Cloud/account integration is explicitly excluded. This is the
FIRST delivered increment; routing/Global EQ/performance/librarian work remains.

Implemented: guarded native undo/redo with expected before/after tone fingerprints
and a bounded helper-side history; discrete switches/dropdowns and named choices;
exact numeric entry by tapping a value; Scene assignment on/off; expression 1/2
assignment, inverted min/max travel ranges and removal; scene name/color and native
copy/swap; all-category model search; nearest-empty Save As selection with stale
query protection. Existing numeric, bypass and full-row move behavior retained.

History exposes only confirmed QCPad atomic edits for this helper/preset. It clears
on save/recall, USB reconnection, preset changes or external tone changes; it never
walks earlier native history. Unknown dynamic-choice metadata is compared strictly
instead of taking the whole editor offline. One native undo/redo send must match
its expected entire tone fingerprint; no uncertain replay. Complex multi-message
operations are not grouped into native undo. Scene flag/expression undo/redo
confirmed exactly; native scene name/color undo did not reverse metadata, so
those actions plus model replacement/removal are excluded and clear app history.
Full-row swap native undo/redo matched exactly. Raw private backups/context/device
checks and readback remain. Assignment preflight errors do not falsely mark a
successful connection as an uncertain hardware write. Scene/EXP assignments require
unassigning the other controller first; this app workflow is explicit.

Physical checks: NEW verified empty32C “QCPad Editor Test” contains starting live
tone. Bypass undo→redo→undo, numeric value/undo, scene flag assignment/removal,
native scene copy AND swap with differing values, expression inverted80%/20% then
clear, Scene H name/color and a discrete option index all confirmed on actual
Pi→QC USB. Actual iPad XCTest then performed bypass→Undo→Redo→Undo over BLE/Pi,
waiting for confirmed native history availability each time. Separate fresh native
readback verified all model/scene/expression data, scene names/colors, stomps and
routing restored; only own saved spare reloaded to clear dirty state. Existing
owner saved presets untouched. Initial numeric test omitted the current wire value
in its harness context and was rejected BEFORE writing; corrected harness passed.

Validation:31 QCPad Python tests,115 helper Python tests; full existing browser
suite plus discrete controls/exact entry/Scene-EXP exclusion/reverse ranges/metadata/
Undo-Redo and nearest-empty Save As checks. Three tablet layouts fit without body
scrolling; parameter controls were resized to keep assignment buttons inside the
strip. Signed dual bundle includes editor_features.py; direct iPad full USB remains
unqualified. iPad0.5.0(19) installed and launched; foreground idle prevention true.
No TestFlight, cloud or new Mac helper binary. Pi code is deployed; Mac helper source
is updated but its installer still needs a later build in this ongoing task.

Remaining authorized work: routing (split/mix/gate/output), Global EQ/physical I/O,
clipboard, fuller performance/tuner/metronome/MIDI/Looper and local librarian tools.
Read-only EQ/settings metadata research has begun; the first catalog discovery used
an unsupported .values() accessor and did not change settings. Do not invent unmeasured
frequency/Q/output-level scales or advertise new EQ controls before qualification.
No studio audio/network changes, Pi storage repair or changes to isolated DHCP.

# QCPad 0.4.3 (18) — full-row native exchanges, 2026-11-27

Owner asked to rearrange a full row without losing effects/settings. The former
empty-cell workaround is superseded WITHIN a row. CorOS4.1.1 accepts one GridMove
frame containing source→destination is_drop=True and destination→source
is_drop=False. Both elements marked True destructively replace a destination;
both False do not commit. Mixed-drop exchange preserves the existing native
models: no recreation, temporary cell, DSP allocation, or parameter rewrite.

After one send, require both endpoint signatures, the full normalized model-data
multiset and expected stomp assignments to match readback. Signatures include all
scene values, expression assignments/ranges, bypass data, capture/IR strings and
model flags; dynamic options compare stable selected meaning. No uncertain write
is retried. The iPad still shows the pending swap immediately. Same method is in
the embedded native engine, whose physical direct-iPad USB qualification remains
pending.

Important boundary: firmware's mixed-drop exchange is row-local. Across different
rows, the mixed-drop pair was a no-op; two True drops were destructive on the
NEW test spare and immediately restored from its saved copy. Retain the previously
qualified cross-row temporary-cell algorithm. Crossing two different full rows
still requires an empty cell and is rejected before any write; do not claim that
cross-row limitation is solved by the same-row feature.

Actual hardware: created a new verified empty “QCPad Full Row Test” copy of the
starting live tone. All eight cells in row1 occupied. Native distant-end, amp/amp,
and capture/other swaps preserved both endpoint parameters, all model data, stomp
assignments and same-row routing. Test changes restored only this saved new spare;
existing owner saved presets untouched. Physical iPad XCTest then dragged row1
position1 onto occupied position8 over BLE→Pi→QC USB, waited for the helper's
confirmed command reply, dragged back and received the second confirmation. Both
labels restored. A separate fresh native readback after stopping that iPad session
verified ALL effect data, grid positions, stomps and routing against the saved
starting snapshot; reloaded only the own spare to clear dirty test metadata.

Automated validation:103 helper Python tests,19 QCPad Python tests (including
same-model/different-settings swaps,32 occupied synthetic cells, scene/expression
data, changed-settings rejection and one-send/no-replay), full browser suite and
one actual iPad drag XCTest passed. XCTest is skipped unless the explicit
QCPAD_SPARE_WRITE_TESTS=1 test environment is set, and refuses a different preset.
The debug-only confirmation label exists only with --verify-spare-drag; normal
launch has no diagnostic label. The first touch test stopped before writes because
its spare-name assertion queried StaticText instead of the actual preset button;
corrected selector and the fresh test passed. iPad initially required owner unlock.

No TestFlight upload or new Mac helper installer. Pi service source deployed and
hash checked; native direct iPad editing remains unqualified. Existing Pi storage
history and isolated Mac DHCP unchanged; no audio/network configuration changes.

# QCPad move correction / Pi service — occupied-block move correction, 2026-11-26

Owner clarified iPad dragging did not change the pedal. Actual Pi/CorOS4.1.1
qualification found native GridMove drops REPLACE an occupied destination; the
previous optimistic UI showed a swap. Model preservation caught the deletion only
after the write and blocked later edits, while the app still showed USB connected.
Two opposite moves in one frame also delete a model; drop=False does not commit.

Occupied moves now park the destination in an empty cell in one of the two involved
lanes, move source to destination, then move the parked effect to the source. Every
step requires native readback of the exact model/parameter multiset, destination,
vacated source and expected stomp assignments. Stop at the first uncertain step;
never retry or automatically save. If both involved lanes are full, reject BEFORE
any native write rather than creating an unrelated parallel path or replacing an
effect. Empty destinations use one native move. Native iPad engine shares the fix,
but direct physical iPad USB editing remains unqualified.

PedalBridge state exposes writesBlocked. QCPad displays Refresh required, rejects
further mutations, keeps read-only selection/Refresh and tuner-off available, and
adds Refresh in Gig View. Successful read-only Refresh clears the blocked state.
Private diagnostics are bounded and cannot mask the original error on storage I/O.

Actual tests: new verified empty 32F “QCPad Move Check”; empty and occupied same-row,
cross-row-empty and cross-row-occupied moves confirmed. Each test restored only this
new saved spare. Guarded swap preserved full model/parameter data and stomp mappings.
An earlier occupied replacement had removed one effect from the owner's live
unsaved tone. Recovered its exact parameters from the automatic pre-error backup,
restored original grid/stomp mappings, verified routing, saved into NEW empty 32E
“QCPad Recovered Tone”, and independently reloaded/verified all14 effects. Original
saved owner presets were never overwritten. 32F preserves the 13-effect debugging-
start tone; recovered32E is selected at delivery. Private native backups stay off Git.

Installed 0.4.2(17) on M1 iPad Pro. Actual BLE→Pi→QC USB connection and32-cell screen
passed; unchanged idle polling remains compact. Browser tests cover real drag
callbacks/optimistic rollback and blocked-write UI with held synthetic replies.
99 helper Python tests,11 QCPad Python tests, full browser suite, signed build and
bundle validation passed. Two installer mirrors passed complete SHA256 readback.
No TestFlight upload. PedalBridge Mac source has the fix; this session deployed and
qualified the Pi service, not a newly packaged Mac app.

# PedalBridge0.4.1(6) / owner appliance — November26,2026

-89 Python tests pass. Added Matrix-only Hybrid lease ownership, refusal of native
  editor channels on that lease, matching USB MIDI/channel enforcement, USB absence
  refusal, preservation/idempotence of BlueZ settings, and physical QC USB presence
  distinguished from a working editor connection.
- Actual iPad/Pi BLE/USB state + typed helper settings and Pi worker restart/fresh
  auto-reconnect pass. Actual iPad/Mac BLE/native Wi-Fi state passes. Hybrid direct
  Stadium Wi-Fi plus exclusive Pi USB Matrix lease and simulated direct-Wi-Fi absence
  fallback pass. A further actual Hybrid restart retained the direct editor
  connection and automatically restored the Matrix lease. No saved tone or mixer
  value writes in these transport checks.
- Native on-iPad UI checks pass for Full↔Hybrid, saved-mode launch without selector,
  and immediate switch presentation with delayed rejection rollback in a synthetic
  harness. Android signed1.3.1(11) emulator install/launch passes; physical Android
  Bluetooth/discovery/Matrix acceptance remains pending.
- Pi is booted on official supply; throttled=0x0. Bridge/Bluetooth/USB/home Wi-Fi
  auto-started, optional web socket remains disabled. Prior SD ext4 block bitmap
  checksum damage persists; no mounted fsck, card rewrite or Codex repair attempted.
- BlueZ reverse GATT discovery was requesting protected iPad services and escalating
  to system pairing. Set ReverseServiceDiscovery=false on the dedicated peripheral;
  disable WirePlumber Bluetooth MIDI monitor and use explicit BT_SECURITY_LOW. A
  filtered fresh-connection trace showed no SMP pairing request; successive on-iPad
  mode/relaunch tests had no pairing-dialog interruption. USB MIDI remains available.
- UI files/protocol state remain separate, typed edits/backups/readback preserved;
  no uncertain write replay. QCPad Bluetooth/Linux HID filter qualification remains
  deferred, with USB-present/editor-unavailable status rather than misleading cable
  absence. No TestFlight upload. Installed source hashes compared on actual Pi.

# QCPad 0.3.1 (13) / PedalBridge 0.2.1 (4) — 2026-11-24

Local Network permission is resolved; the physical iPad Pro connects to the real
QC through pinned TLS. Separate Stomps, Scenes, Gig View and Tuner buttons are
implemented. Native mode events update the app. A single changed model/parameter
block focuses its controls and corresponding catalog entry. Pure pedal screen
selection is NOT supported: the complete inbound frame trace during owner amp /
delay selections contained no identifiable selection message, and no safe outbound
open-block-editor command was found. Do not claim bidirectional editor-window sync.

Dragging uses an immediate local ghost and holds the touched DOM stable during
polling. Native text selection/callouts are disabled on noneditable controls.
Confirmed placement waits for the pedal response; queued edits are discarded if
connection, preset, scene or model changes. No uncertain write retries.

Owner explicitly authorized one newly empty spare and restoration. The current
dirty tone was privately backed up and saved into that spare without overwriting
any existing preset. Hardware checks passed: native Stomp/Scene/original mode
readback; block move out and back; small amp parameter write/readback; exact saved
spare reload, clean dirty flag, original mode restored; directory comparison shows
all prior entries unchanged and only the new spare. Dynamic TRIGGER option labels
and metadata stayed identical through all eight scenes despite wire rescaling.
Gig View requests and identity-checked tuner on/off sends succeeded; physical
screen appearance/tuner state were not independently confirmed. The first move
included a slow initial directory burst; return move was about 1.46 seconds end to
end. Immediate finger tracking is browser-tested, not a physical touch latency claim.

23 helper unit tests, three browser tablet layouts and the sync/touch regression
suite pass. The suite covers stable active-drag DOM, one move, changed-block follow,
mode/tuner requests, scene updates and reconnect selection reset. Mac helper now
waits for its child to stop on quit, with a bounded own-child watchdog; clean quit
left no helper orphan. Research frame capture is local opt-in only; private raw
traces, presets and pairing material must never be committed.

Final signed build13 installed in place on physical Pro. Fresh native report
confirms connected=true, 32 cells, controls, all four mode buttons, selection/callout
styles disabled, landscape 1366×999, bridgeOnly=true and driverBundled=false.
Screenshot inspected; selected model highlighted and footer visible.
No TestFlight upload, Pi qualification or full desktop feature parity claim.

---

# PedalBridge0.2.0(3) / Quad Cortex — November24,2026

- Signed standalone Mac package installs/runs and automatically connects both saved
  Stadium USB and unique Quad Cortex USB. Native UI confirms both adapters. QCPad
  and Stadium leases are separate; synthetic tests verify no competing QC owner.
-19synthetic auth/lease/replay/input-bound/context tests pass, including all prior
  Stadium tests. Unknown operations, stale device/generation/preset/scene/model/
  parameter, repeated IDs and second QC owner are refused before hardware actions.
- Actual QC CorOS4.1.1: bound HID interface5 usage1/0, native identity, four rows,
  600visible catalog models and preset directory read. Packaged pinned TLS and
  native Swift client read stable preset/scene/control state without writes.
  Deliberately wrong certificate pin refused; malformed pairing fields refused.
- Native regular-iPad simulator connects to actual packaged helper,32cells/controls,
  no embedded driver/Python, landscape. Three browser tablet layouts pass. Physical
  Pro QCPad0.3.0(12) install succeeds; Local Network permission/connection check is
  pending in QCPad TESTING.md. Do not equate simulator with physical acceptance.
- Native Mac QC MIDI endpoint identity/online checks pass without sending MIDI.
  Tuner/tap, actual parameter/model edits/save/restoration and all other QC writes
  are not physically qualified in this task. No QC DSP/preset write authorization
  requested or used, no original preset recalled or saved, no audio/default/gain
  settings changed. Firmware/profile is locally experimental, not upstream verified.
- Pi/AP and Linux performance MIDI remain unqualified. No TestFlight upload.

## 2026-11-26 — actual Pi Quad Cortex HID qualification

The connected CorOS 4.1.1 QC enumerated interface 5 with usage metadata 0/0 on
Pi hidapi-libusb, whose path is USB topology rather than /dev/hidraw. A strict
sysfs fallback now checks VID/PID, interface number/class and the complete measured
32-byte report-descriptor SHA256 before accepting this metadata omission. Neither
another HID interface nor a VID/PID match alone is sufficient.

The libusb handle opened but its Version handshake stayed silent. The new Linux
transport uses the descriptor-matched hidraw endpoint and the existing QC-only
udev group permission, avoiding USB configuration/audio/MIDI claims. The actual
Pi service then completed the native CorOS 4.1.1 gate and reported connected USB.
No preset recall, parameter or save write was used for this qualification.

QCPad0.4.0(15) on the actual M1 iPad Pro completed Bluetooth discovery/selection,
live QC grid read and saved-helper reconnect after app restart. The optional
compactState handshake returns a 48-byte unchanged result instead of repeating a
56,329-byte idle snapshot. Local Pi loopback read measurements were 58.9ms for the
first hardware-backed snapshot and about6ms for unchanged reads; these are NOT
end-to-end Bluetooth latency measurements. This session performed no QC tone/save
writes. Full direct iPad USB qualification is separate and still pending a cable
move. All94 helper tests pass, including metadata/descriptor rejection, partial
HID write no-retry, single-owner/identity guards and compact changed-state delivery.

## Pi preset dependency-note repair — November29, 2026

The running0.5.1 Pi contained a stale `qc_engine/preset_files.py` missing the
already implemented dependency-note exporter. Its preset import/export code
otherwise matched the current module. With both editor clients idle and the Pi
on stable power, the original module was backed up privately and the existing
notes-only module installed atomically with before/after checksum guards. Only
the helper service was restarted; no preset, audio, network, login or OS settings
were changed. The advertised runtime remains0.5.1 plus this backport.

Three focused dependency tests failed on the stale Pi module, then all ten
preset-file/dependency tests passed against the installed module on the Pi.
Coverage includes readable Capture and both IR-slot references across scenes,
exact reference IDs/block locations, safe missing-name warnings, matching
embedded/sidecar notes, unchanged native payload and empty-slot import guards.
The update uses the existing tracked export implementation, not a new file
format or asset/audio transfer. Final live iPad/Pi export verification is pending
the owner's requested cable move; do not claim it from synthetic tests.

## QCPad preset sound check — November29,2026

The exported text now uses plain language: Sounds needed, what the preset saves,
and steps for adding matching Captures and IR WAV files to another pedal. The
internal export field names remain compatible. Import preview reads all scene
Capture IDs and both IR slots from the native payload and freshly inventories the
destination library. Missing and unchecked sounds are distinct; matching names
alone never prove a match. Missing/unchecked imports require explicit Boolean
consent tied to the preview and a matching fresh check immediately before CREATE.
A changed list rejects stale consent without writing. Empty-slot/name and original
preset preservation guards remain; no automatic import/write replay is added.

17 focused preset tests pass locally and on the actual Pi, covering all-scene IDs,
both IR slots, partial/unavailable listings, wrong-ID same-name, cancellation,
explicit continue, all-present import and stale consent. The module was backed
up, atomically replaced and read back on the existing Pi; only the helper service
was restarted, with the iPad editor stopped. Installed module SHA256:
`55874b50e0fff780c61b755fc4ea9c396499dd92591df62c6e2d4d02cdc9e12a`.
Pi still advertises0.5.1 with this targeted backport, not a complete0.5.2 install.
No OS/network/settings/audio/library files were changed.

Actual full iPad56 via Pi Bluetooth→QC USB read-only warning/cancel test passed
using deliberately absent synthetic Capture/IR IDs. Native preset and location/
scene/dirty state stayed unchanged, with zero editor writes. No test sound was
imported. The populated success/explicit-continue branches are fixtures, not a
new hardware audio-transfer claim. Mac helper app remains0.5.2(23) with its prior
bundled engine; no Mac helper rebuild/distribution was started. Mac QCPad sound-
check build/testing is deferred at the owner's request.

## iPad57 import hardware follow-up — November29,2026

Actual iPad Bluetooth/Pi/QC USB tests now pass: cancel a preset with unavailable
Capture/dual-IR selections without importing; explicitly Continue into an empty
slot with missing blocks bypassed; import the IR WAV and then normally import the
preset with its matching existing Capture and both IR slots present. Complete
native comparisons independently confirm retained settings. Actual sound-list text
contains the Capture/IR names, with no IDs. Warning copy is short and grouped by
sound type, with Cancel / Continue and no checkbox.

Hardware found that File CREATE/LOAD resets Capture controls/bypass and can clear
IR selections even when their WAV already exists. Initial loading checks tolerate
only the known Capture-value/bypass and IR-selection resets. The new slot is
materialized and recalled once; available IRs are assigned using typed IR controls,
Capture controls are restored, bypass is applied in a separate message, and Save
plus complete strict native readback confirms the result. Missing sound fields may
resolve to the device's unavailable fallback, but their blocks are kept bypassed;
other control/scene/expression/structural state remains strictly checked. Tokens
are consumed before CREATE; uncertain writes are never retried automatically.

All stopped test runs were restored before proceeding. Final owner tone/location/
scene/dirty state, occupied preset listing and full IR-library metadata restored.
Only the known new spares and generated IR/source were removed; no existing
Capture/IR file was changed.22 targeted preset tests pass on actual Pi, including
native-reset simulation, strict unrelated-control comparisons and typed IR recovery.
QCPad182 Python tests and full browser tests pass. Tests used actual WK/native calls,
not new physical finger or external file-provider coverage.

Pi still advertises0.5.1 with this targeted engine update; installed module SHA256:
`ad3fd587ec9eca42418028caf10836b187a5b029a99443e770a971f008d574d1`.
No OS/network/account changes. Root diagnostic session ended and sudo cache cleared.
Mac helper package and Mac QCPad remain unchanged; their rollout is owner-deferred.

## Mac helper refresh for full iPad57 — November29,2026

Built full Mac PedalBridge0.5.2(24) in isolated build/IOSClient57 from the canonical
engine, including the musician-facing Capture/IR export note and import checks.
264 helper tests pass. Frozen packaged preset_files, backend, edit_history and
quad_cortex modules compare equal to compiled source, ignoring source filenames
only. Complete Developer ID application signature passes deep/strict verification,
with hardened runtime and secure timestamp.

Installed after clean app shutdown. Saved Mac helper preferences compare equal;
existing app-support data was retained without resetting pairing or connection
choices. Fresh status confirms Stadium reconnects by USB and QC correctly remains
offline while attached directly to iPad. Actual full iPad57 over Bluetooth to this Mac and QC USB passed70 core and16
librarian checks. Automatic mode selected the Mac without manual pairing/choice.
The actual exported native spare matches the native-captured complete fingerprint.
After normal Stop/Start, UI again reports QC USB and QCPad connected. Existing
owner presets/settings remain protected; final original restoration awaits the
remaining Pi route and return to native iPad USB.
This is a helper update, not a Mac QCPad app rollout or a notarized public installer.

The validated owner Mac app zip was copied to both Latest Version folders with
complete SHA-256 readbacks. The extracted archive's148 regular files and symlinks
match the signed app; old affected zip is retained privately outside the share.
Inventories identify build24 and explicitly say not notarized. This is not a
notarized public-distribution installer. Unrelated installers/Pi images untouched.
