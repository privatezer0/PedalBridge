# PedalBridge Public Beta Acceptance Checklist

Use this as the release-candidate acceptance record for QCPad, StadiumPad and PedalBridge. macOS coverage includes both client apps and the Mac helper. Test on the actual iPad Pro, regular iPad, 8-inch Android tablet, 12-inch Android tablet, Mac and physical Pi 5 that the beta will support.

Automatic is the default: direct USB first; without USB, StadiumPad offers Wi-Fi or PedalBridge and QCPad tries its saved PedalBridge. A deliberate manual choice in Connection Setup overrides Automatic and must survive relaunch. QCPad has no direct QC Wi-Fi or Stadium-style Hybrid mode.

Every case below starts Not run for this candidate. Existing test reports may be linked as supporting evidence but do not turn a different build/device/route into a current pass. This is a plan, not a declaration that the beta is ready.

## How to run and record results

Statuses: Not run, Pass, Fail, Blocked, or N/A. N/A requires a reason tied to the published feature/compatibility table. Blocked is not Pass. Each completed run must record test ID, route ID, actual build versions, pedal firmware, OS/device, tester/date, observed result, issue/evidence link and restoration result. Keep raw pedal backups and private identifiers outside public repositories.

P0: must pass for every advertised applicable feature/route before public beta. P1: fix or explicitly review and accept with a documented limitation. Every claimed transport is mandatory. An unapproved DriverKit distribution entitlement, an unusable core route, data loss, stuck recording/mute/solo, or failure to preserve the original tone blocks that claim/release.

Start with read-only connection and UI checks. Then use owner-authorized newly verified empty spares, a private saved/live backup and a verified restore path. Do not run global, mixer, looper or file-write tests against existing owner content. Hardware changes during a run invalidate stale client context; never retry an uncertain write automatically.

For every route configuration, run CON, the relevant editing/mixer checks, applicable PL checks, and REL restoration/reliability checks. Run the complete feature packs on direct USB and Full PedalBridge for every advertised client platform and both helper hosts. Test Hybrid editing plus its Matrix path and fallback explicitly. Unsupported features are tested for honest disabling, not invented functionality. Record multiple executions per case rather than overwriting a pass from another route.

Official-editor takeover applies when the pedal shares a Mac with the helper or Mac client. For direct tablet USB, physically moving the cable is a disconnect/reconnect test, not simultaneous ownership. A Pi cannot infer that an editor is open on an unrelated Mac and must not claim it did. Keep listening volume low for mixer/global/looper checks.

Suggested order: distribution/install and read-only routes; core controls on spares; structural edits and undo/redo; files/librarian; scenes/performance; Matrix/globals/loopers with full restore; official-editor takeover; failure/reconnect; long-run latency/soak; final signed-package repeat and sign-off.

## Release gates still requiring verification

Current release gates to carry forward: Apple DriverKit distribution request has been submitted for QCPad but approval and a distributed direct-USB installation still require verification. 2-Track Looper stays disabled. Current USB-first/manual-override changes require final installed-build route checks. Mac signed-package privacy/connection acceptance, actual Pi clean-image first boot/setup/radios and all untested platform/route combinations stay open until their run records pass. A successful development install, emulator run or CLI connection does not close these distribution/hardware gates.

## Connection configurations

| Run | Client | Connection | Helper | Pedal upstream | Matrix | Result |
| --- | --- | --- | --- | --- | --- | --- |
| Q01 | M-series iPad Pro | Direct USB | None | QC USB | N/A | Not run |
| Q02 | Regular non-M-series iPad | Direct USB negative check | None | QC USB | N/A | Not run |
| Q03 | M-series iPad Pro | Full PedalBridge Bluetooth | Mac | QC USB | N/A | Not run |
| Q04 | M-series iPad Pro | Full PedalBridge Bluetooth | Pi 5 | QC USB | N/A | Not run |
| Q05 | Regular iPad | Full PedalBridge Bluetooth | Mac | QC USB | N/A | Not run |
| Q06 | Regular iPad | Full PedalBridge Bluetooth | Pi 5 | QC USB | N/A | Not run |
| Q07 | 8-inch Android | Direct USB | None | QC USB | N/A | Not run |
| Q08 | 8-inch Android | Full PedalBridge Bluetooth | Mac | QC USB | N/A | Not run |
| Q09 | 8-inch Android | Full PedalBridge Bluetooth | Pi 5 | QC USB | N/A | Not run |
| Q10 | 12-inch Android | Direct USB | None | QC USB | N/A | Not run |
| Q11 | 12-inch Android | Full PedalBridge Bluetooth | Mac | QC USB | N/A | Not run |
| Q12 | 12-inch Android | Full PedalBridge Bluetooth | Pi 5 | QC USB | N/A | Not run |
| Q13 | Apple Silicon Mac | Direct USB | None | QC USB | N/A | Not run |
| Q14 | Apple Silicon Mac | Full PedalBridge Bluetooth | Mac | QC USB | N/A | Not run |
| Q15 | Apple Silicon Mac | Full PedalBridge Bluetooth | Pi 5 | QC USB | N/A | Not run |
| S01 | iPad Pro | Direct USB | None | Stadium USB | Yes | Not run |
| S02 | iPad Pro | Direct Wi-Fi | None | Stadium Wi-Fi | No | Not run |
| S03 | iPad Pro | Full PedalBridge Bluetooth | Mac | Stadium USB | Yes | Not run |
| S04 | iPad Pro | Full PedalBridge Bluetooth | Pi 5 | Stadium USB | Yes | Not run |
| S05 | iPad Pro | Hybrid | Mac | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S06 | iPad Pro | Hybrid | Pi 5 | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S07 | iPad Pro | Full PedalBridge Bluetooth | Mac | Stadium Wi-Fi | No | Not run |
| S08 | iPad Pro | Full PedalBridge Bluetooth | Pi 5 | Stadium Wi-Fi | No | Not run |
| S09 | Regular iPad | Direct USB | None | Stadium USB | Yes | Not run |
| S10 | Regular iPad | Direct Wi-Fi | None | Stadium Wi-Fi | No | Not run |
| S11 | Regular iPad | Full PedalBridge Bluetooth | Mac | Stadium USB | Yes | Not run |
| S12 | Regular iPad | Full PedalBridge Bluetooth | Pi 5 | Stadium USB | Yes | Not run |
| S13 | Regular iPad | Hybrid | Mac | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S14 | Regular iPad | Hybrid | Pi 5 | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S15 | Regular iPad | Full PedalBridge Bluetooth | Mac | Stadium Wi-Fi | No | Not run |
| S16 | Regular iPad | Full PedalBridge Bluetooth | Pi 5 | Stadium Wi-Fi | No | Not run |
| S17 | 8-inch Android | Direct USB | None | Stadium USB | Yes | Not run |
| S18 | 8-inch Android | Direct Wi-Fi | None | Stadium Wi-Fi | No | Not run |
| S19 | 8-inch Android | Full PedalBridge Bluetooth | Mac | Stadium USB | Yes | Not run |
| S20 | 8-inch Android | Full PedalBridge Bluetooth | Pi 5 | Stadium USB | Yes | Not run |
| S21 | 8-inch Android | Hybrid | Mac | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S22 | 8-inch Android | Hybrid | Pi 5 | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S23 | 8-inch Android | Full PedalBridge Bluetooth | Mac | Stadium Wi-Fi | No | Not run |
| S24 | 8-inch Android | Full PedalBridge Bluetooth | Pi 5 | Stadium Wi-Fi | No | Not run |
| S25 | 12-inch Android | Direct USB | None | Stadium USB | Yes | Not run |
| S26 | 12-inch Android | Direct Wi-Fi | None | Stadium Wi-Fi | No | Not run |
| S27 | 12-inch Android | Full PedalBridge Bluetooth | Mac | Stadium USB | Yes | Not run |
| S28 | 12-inch Android | Full PedalBridge Bluetooth | Pi 5 | Stadium USB | Yes | Not run |
| S29 | 12-inch Android | Hybrid | Mac | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S30 | 12-inch Android | Hybrid | Pi 5 | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S31 | 12-inch Android | Full PedalBridge Bluetooth | Mac | Stadium Wi-Fi | No | Not run |
| S32 | 12-inch Android | Full PedalBridge Bluetooth | Pi 5 | Stadium Wi-Fi | No | Not run |
| S33 | Apple Silicon Mac | Direct USB | None | Stadium USB | Yes | Not run |
| S34 | Apple Silicon Mac | Direct Wi-Fi | None | Stadium Wi-Fi | No | Not run |
| S35 | Apple Silicon Mac | Full PedalBridge Bluetooth | Mac | Stadium USB | Yes | Not run |
| S36 | Apple Silicon Mac | Full PedalBridge Bluetooth | Pi 5 | Stadium USB | Yes | Not run |
| S37 | Apple Silicon Mac | Hybrid | Mac | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S38 | Apple Silicon Mac | Hybrid | Pi 5 | Direct Stadium Wi-Fi + helper USB | Yes | Not run |
| S39 | Apple Silicon Mac | Full PedalBridge Bluetooth | Mac | Stadium Wi-Fi | No | Not run |
| S40 | Apple Silicon Mac | Full PedalBridge Bluetooth | Pi 5 | Stadium Wi-Fi | No | Not run |

For QCPad, non-M-series direct USB is a negative compatibility check. A Mac client connecting by Bluetooth to a Mac helper means two separate Macs. Repeat supported Mac tests for any additional architecture/OS advertised. Legacy LAN-helper paths are additional configurations only if retained and advertised.

## Connection selection and recovery

Both apps on iOS, Android and macOS. Repeat on every supported route.

| ID | Priority | Do this | Pass means | Result |
| --- | --- | --- | --- | --- |
| CON-01 | P0 | First launch with the intended pedal already plugged directly into the client by USB. | Automatic selects direct USB; the correct live preset appears; no wireless chooser or preset write occurs. | Not run |
| CON-02 | P0 | Launch without a direct USB cable. | StadiumPad asks Wi-Fi or PedalBridge. QCPad tries its saved PedalBridge; if none is saved, it offers nearby helpers. | Not run |
| CON-03 | P0 | Restart the app with an old remembered wireless route and a direct USB cable attached. | Automatic respects the attached pedal. Old wireless settings remain available but do not override Automatic. | Not run |
| CON-04 | P0 | Force a manual route in Connection Setup while USB is attached. | The selected route stays selected through polling, foregrounding and relaunch; automatic detection does not fight the override. | Not run |
| CON-05 | P0 | Return from a manual override to Automatic. | USB takes precedence again if attached. Without USB, the documented wireless choice or saved-helper behavior resumes. | Not run |
| CON-06 | P0 | Attach USB while using wireless in Automatic; repeat during a parameter edit. | Switch after the in-flight edit settles; no half-applied edit, duplicate command, replay or change to a different pedal. | Not run |
| CON-07 | P0 | Unplug USB while idle, while dragging a control and while a write is awaiting confirmation. | Controls stop accepting stale edits. Clear recovery appears. No uncertain write is resent over the fallback route. | Not run |
| CON-08 | P0 | Use a charge-only cable, loose adapter, unpowered pedal or unsupported USB hub. | No false Connected badge; message names practical cable/power/driver checks and offers usable settings. | Not run |
| CON-09 | P0 | Connect an unrelated audio/MIDI device; connect two matching pedals. | Unrelated USB does not win. Multiple matching pedals require an explicit choice or a clear ambiguity message; no guessing. | Not run |
| CON-10 | P0 | Choose between two or three PedalBridge installations. | Names distinguish them; only the selected helper controls the pedal. Each app remembers its own helper. | Not run |
| CON-11 | P0 | Close and reopen after a successful helper connection; restart tablet Bluetooth and the helper. | Saved helper reconnects without routine settings dialogs or repeated system pairing prompts. | Not run |
| CON-12 | P0 | Let the helper restart or disappear during an edit, then return. | Fresh session and current pedal state replace stale state. Pending edits are cancelled, never replayed. | Not run |
| CON-13 | P0 | Connect the wrong pedal or replace the pedal behind the selected helper. | Identity mismatch ends the old session; edits remain disabled until a fresh verified connection. | Not run |
| CON-14 | P0 | Open the official desktop editor while the app owns the same physical pedal. | Official editor can take ownership; app releases gracefully and explains the conflict in plain English. | Not run |
| CON-15 | P0 | Close the official editor and tap OK to reconnect. | One fresh connection succeeds; no retry storm, stale edit replay or repeated misleading dialog. | Not run |
| CON-16 | P1 | Turn Bluetooth off or deny Bluetooth access; deny local-network access. | Message identifies the permission or radio needed for the selected route; direct USB remains usable where supported. | Not run |
| CON-17 | P1 | Background, lock, unlock and resume the client; sleep and wake the Mac. | Connection recovers or offers a clear reconnect; session/preset/scene indicators are accurate; no duplicate workers. | Not run |
| CON-18 | P1 | Change Wi-Fi networks or leave the home network while using a Bluetooth helper. | Bluetooth control continues when the pedal is USB-connected to the helper; home internet loss alone is not reported as pedal USB loss. | Not run |
| CON-19 | P1 | Run QCPad and StadiumPad together, using one helper and then separate helpers. | Independent target selection and leases; one app does not steal the other pedal or mix its state. | Not run |
| CON-20 | P1 | Connect two clients to the same pedal through one helper. | Ownership policy is clear. The second client receives an understandable busy response; no competing writes or accidental lease theft. | Not run |
| CON-21 | P1 | Read every connection badge before, during and after route changes. | USB, Wi-Fi, Full PedalBridge, Hybrid or No connection matches the route actually in use; no stale success badge. | Not run |
| CON-22 | P1 | Dismiss a connection error and open Settings instead of reconnecting. | User can change route or cancel; no modal loop or forced login/pairing-link workflow. | Not run |

## PedalBridge common appliance tests

PedalBridge Mac and Pi; Stadium and QC tested separately and concurrently.

| ID | Priority | Do this | Pass means | Result |
| --- | --- | --- | --- | --- |
| PB-01 | P0 | Start the installed helper with Stadium attached by USB. | Automatically discovers the correct pedal without opening a dashboard; reports USB and Matrix capability accurately. | Not run |
| PB-02 | P0 | Start without Stadium USB, with Stadium reachable on Wi-Fi. | Finds the intended Stadium over Wi-Fi; Matrix unavailable; no stale USB capability. | Not run |
| PB-03 | P0 | Start with Quad Cortex USB; disconnect/reconnect and restart the QC. | Exact supported HID editor endpoint is used; not an open-but-silent interface; clear offline/online status. | Not run |
| PB-04 | P0 | Attach both pedals, then remove only one. | Independent statuses and leases; the other pedal remains usable; never routes one protocol into the other device. | Not run |
| PB-05 | P0 | Plug/unplug Stadium USB while its Wi-Fi route exists. | USB-first policy and identity are respected; route switch creates a fresh session and never replays an edit. | Not run |
| PB-06 | P0 | Restart the helper service from each client Preferences tab. | Machine stays running; selected client reconnects to fresh state; no duplicate helper process or stuck lease. | Not run |
| PB-07 | P0 | Restart the helper process abruptly during a pending write. | New worker does not replay the command; client explains uncertainty and refreshes before more edits. | Not run |
| PB-08 | P0 | Keep two helper installations available and choose each deliberately. | Discovery names remain distinct and saved helper identity remains stable after service/host restart. | Not run |
| PB-09 | P0 | Reconnect a previously paired tablet repeatedly and reboot both sides. | Bond persists where supported; no routine numeric pairing prompts, link pasting or login requirement. | Not run |
| PB-10 | P0 | Connect multiple clients and both target apps concurrently. | Supported reader/editor ownership is enforced; reconnect does not steal an active client; one pedal cannot block the other. | Not run |
| PB-11 | P1 | Show statuses, upstream type and Pi settings in the dedicated client tab. | Correct online/offline, USB/Wi-Fi and helper name; Mac does not expose misleading Pi-only Wi-Fi controls. | Not run |
| PB-12 | P1 | Turn the optional troubleshooting dashboard on/off from the client. | Off by default after boot as intended; editor keeps working in both states; start/stop does not restart the machine. | Not run |
| PB-13 | P1 | Open troubleshooting dashboard, terminal and Copy pairing link where retained. | Copy gives a usable value or clear browser-permission fallback; terminal/session failure does not kill pedal control; no unwanted web login loop. | Not run |
| PB-14 | P0 | Open the official editor on the host with the pedal attached. | Helper releases cleanly for the official editor and does not immediately reclaim the USB interface; clients explain takeover. | Not run |
| PB-15 | P0 | Recover after closing the official editor and client acknowledgement. | One fresh session; correct pedal state; no duplicate workers, stuck USB handle or background contention. | Not run |
| PB-16 | P1 | Run with home internet down but working local Bluetooth/USB. | Pedal editing works offline; unavailable internet-dependent tools do not block the appliance. | Not run |
| PB-17 | P1 | Soak with both pedals and representative edits for 60 minutes. | No disconnect, unbounded memory/CPU/backlog or progressive latency; logs stay bounded and usable. | Not run |

## PedalBridge Mac installation and lifecycle

Installed macOS PedalBridge package on every advertised Mac architecture/OS.

| ID | Priority | Do this | Pass means | Result |
| --- | --- | --- | --- | --- |
| PBM-01 | P0 | Download and install on a clean Mac from the actual public installer. | Developer ID signatures, notarization/stapling and Gatekeeper acceptance are valid; no developer account or ad-hoc workaround needed. | Not run |
| PBM-02 | P0 | Update an existing installation and roll back to a known-good installer. | Preserves intended configuration/bonds; rollback is documented and does not remove unrelated applications. | Not run |
| PBM-03 | P0 | Launch, close/reopen window, quit app and reboot/login. | Configured autostart works; deliberately stopped service stays stopped; closing a window does not create duplicate services. | Not run |
| PBM-04 | P0 | Test USB access, Bluetooth advertising/discovery and applicable local-network permissions as a normal user. | Actual installed app works with required permissions; no blanket privileged process or wrong user data directory. | Not run |
| PBM-05 | P1 | Connect Stadium and QC through separate supported hubs, then direct ports. | Target detection and reconnect remain correct; audio interfaces and unrelated USB devices stay usable. | Not run |
| PBM-06 | P1 | Change host Wi-Fi and sleep/wake with a tablet still connected over Bluetooth. | Documented reconnection behavior; USB editing recovers without duplicated writes or stale target state. | Not run |
| PBM-07 | P1 | Use client Pi-only Wi-Fi settings while connected to the Mac helper. | Controls are hidden/disabled with a clear host-type explanation; Mac studio network settings are not modified. | Not run |
| PBM-08 | P0 | Uninstall/reinstall using the documented path. | Only PedalBridge files/services are affected; no abandoned startup worker; preserved/removed configuration behavior is stated. | Not run |

## PedalBridge Pi image setup and portable use

Physical Raspberry Pi 5 with official adequate supply; freshly flashed public candidate image.

| ID | Priority | Do this | Pass means | Result |
| --- | --- | --- | --- | --- |
| PBP-01 | P0 | Verify checksum, flash and full-readback the downloadable image to a known-good SD card. | Exact image bytes verify; supported card sizes and flashing steps are documented; no owner home directory or private configuration. | Not run |
| PBP-02 | P0 | First boot with no Ethernet, monitor, keyboard or known home Wi-Fi. | Hotspot becomes visible within the documented boot window; tablet can discover/control the appliance headlessly. | Not run |
| PBP-03 | P0 | Complete the first-run guided setup from a phone/tablet. | Choose helper name, region, home Wi-Fi and hotspot settings with clear progress, errors and recovery; no desktop tools required. | Not run |
| PBP-04 | P0 | Join home Wi-Fi with correct credentials, then reboot. | Home network reconnects persistently; tablet Bluetooth remains independent; internet tools work when internet is available. | Not run |
| PBP-05 | P0 | Try an incorrect Wi-Fi password or unavailable SSID. | Setup explains the failure and preserves/reverts to a reachable hotspot; device does not become inaccessible. | Not run |
| PBP-06 | P0 | Take the Pi away from home and boot it with both pedals attached. | Automatic hotspot fallback works; offline Bluetooth/USB control works; no home router or Ethernet dependency. | Not run |
| PBP-07 | P0 | Return home after portable use; turn the home router off/on. | Client/fallback policy is predictable and stable; no repeated AP/client flapping; discovery remains usable. | Not run |
| PBP-08 | P0 | Change Wi-Fi using client Preferences while connected over Bluetooth. | Pi-only settings apply and report success/failure; Bluetooth control remains available; secrets are not shown in logs. | Not run |
| PBP-09 | P0 | Change hotspot name/password, cancel a change and reboot. | Settings persist, cancel is harmless and reconnect instructions are correct; no stale advertised identity. | Not run |
| PBP-10 | P0 | Use SSH over home Wi-Fi, hotspot and Ethernet troubleshooting. | Correct documented hostname/address and account setup; no shipped owner SSH credentials/keys; DHCP is not required from the developer Mac. | Not run |
| PBP-11 | P1 | Test optional Codex CLI installation and user login from a fresh image. | CLI works with the new user own authorization; no creator account/session/API key is bundled; pedal service works without Codex. | Not run |
| PBP-12 | P0 | Boot with no pedals, then hotplug one and both in either order. | Services become ready without manual restart; exact USB targets and Matrix availability appear on the clients. | Not run |
| PBP-13 | P0 | Cold boot/reboot the Pi ten times with pedals attached. | Every boot starts the intended service and retains bonds/preferences; optional dashboard remains off by default. | Not run |
| PBP-14 | P0 | Restart only PedalBridge from a client and from SSH. | Host stays up; USB handles and BLE advertising recover; no stranded client or duplicate worker. | Not run |
| PBP-15 | P0 | Verify Bluetooth discovery and remembered reconnect from iPad, Android and Mac clients. | Each supported client finds the stable helper identity; repeated pairing prompts are absent; ownership behavior is clear. | Not run |
| PBP-16 | P1 | Run on a crowded home Wi-Fi network and in portable hotspot mode. | Measure real command latency/dropouts; Bluetooth is not assumed immune to 2.4 GHz interference. | Not run |
| PBP-17 | P0 | Inspect filesystem and boot/service logs after normal reboot and the soak test. | No filesystem corruption, repeated crash loop or undervoltage events with the official supply. | Not run |
| PBP-18 | P1 | Simulate full log/storage quotas on a disposable test image; interrupt a diagnostic web session. | Bounded logs and clear storage error; appliance service continues or fails recoverably; no infinite write loop. | Not run |
| PBP-19 | P0 | Update the helper/image using the documented supported procedure and recover to the prior release. | User settings and bonds survive as stated; recovery instructions work; no undocumented destructive reflash. | Not run |
| PBP-20 | P0 | Boot the final clean image on actual Pi hardware, not only an emulator. | Wi-Fi, Bluetooth, USB, discovery, reboot and first-run setup pass on the physical Pi; VM success alone does not close this gate. | Not run |

## Latency reliability and final release

All products and every advertised platform/route; use final signed distribution artifacts.

| ID | Priority | Do this | Pass means | Result |
| --- | --- | --- | --- | --- |
| REL-01 | P0 | Record exact app build, helper build, firmware, device model, OS, route and tester for each run. | A pass applies to that combination only; historical checks and different binaries do not silently count as current passes. | Not run |
| REL-02 | P0 | Capture a private baseline of saved preset bytes, unsaved tone, location/scene and affected globals. | Authorized new spares and full restoration plan verified before any hardware write; original saved files never used as test destinations. | Not run |
| REL-03 | P0 | Complete every applicable test in the selected route/device run; restore and compare afterward. | Original saved and unsaved state, scene/location, assignments and globals match the baseline exactly; no residual mute/solo/tuner/loop recording. | Not run |
| REL-04 | P1 | Measure at least 30 preset changes, model changes, drags and parameter edits per route. | Report UI response and pedal-confirmed timing separately, median and 95th percentile, failures and device/build context. | Not run |
| REL-05 | P1 | Apply proposed latency targets to optimized release builds. | Local feedback target <=100 ms; native confirmation target <=500 ms median and <=1 second p95 for simple edits on a healthy link. Review exceptions by operation; these are acceptance targets, not measured results. | Not run |
| REL-06 | P0 | Run 100 mixed actions and 20 disconnect/reconnect cycles per client and core route. | No wrong target, data loss, permanent freeze, stale successful status or unexplained connection loss; final native state matches intended actions. | Not run |
| REL-07 | P1 | Soak 60 minutes on each core route and one 2-hour mixed dual-pedal session. | No crash, progressive latency, unbounded memory/log growth or battery/foreground sleep defect; record disconnect count. | Not run |
| REL-08 | P0 | Install QCPad/StadiumPad through TestFlight on a tester device and signed Mac/Android packages on clean devices. | Capabilities in the delivered binaries match documentation and tested source; direct QCPad USB remains gated on Apple approval and real attachment. | Not run |
| REL-09 | P0 | Audit public source, packages, Pi image and release notes. | No owner accounts, tokens, SSH/private signing keys, passwords, presets, Captures, IR audio or local identifiers; original license/credits retained. | Not run |
| REL-10 | P0 | Review all errors using ordinary language and simulate every major failure. | Explains what failed, what to check and how to reconnect/change settings; raw socket/IP traces stay in optional diagnostics. | Not run |
| REL-11 | P0 | Publish a supported-feature/route table and known limitations with the candidate. | 2-Track remains disabled; QC has no direct Wi-Fi/Hybrid; IR export source-retention limitation and experimental preset compatibility are explicit. | Not run |
| REL-12 | P0 | Approve the release candidate only after reviewing failures, blockers and exclusions. | All applicable P0 cases pass; P1 failures fixed or individually accepted/documented; no remaining corruption/crash/core-route blocker. | Not run |
| REL-13 | P1 | Verify download page, user guide, screenshots, checksums, issue-report template and rollback link. | Actual released screenshots and supported platforms; no broken links or premature public-beta invitations; website design remains a separate approved task. | Not run |

## Run record

- Candidate and Git commit:
- App/helper versions and package checksum:
- Client model/OS and pedal firmware:
- Route run ID and tester/date:
- Test IDs and Pass/Fail/Blocked/N/A results:
- Observed result and issue/evidence reference:
- Original saved and unsaved tone restored:
- Globals/mixer/looper/files restored:
- Remaining blockers and owner release decision:
