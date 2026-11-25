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
