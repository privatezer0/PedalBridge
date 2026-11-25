# PedalBridge

Read README.md and docs/ARCHITECTURE.md. This is the owner's explicitly requested tablet-to-helper-to-pedal architecture. Stadium first; Quad Cortex later. Keep builds and private settings on external Alian. Do not alter studio audio routing, default devices, input gain, pedal firmware, presets or unsaved edits.

Transport preserves StadiumPad's typed commands, serialized transactions, backups and readback. Never retry uncertain writes. Hardware write qualification requires explicit authorization and a newly verified spare. Pairing uses TLS certificate pinning and a private random token. Never log pairing tokens, raw payloads, device serials or preset data; never commit them. Only a single tablet editor lease owns a target at a time. Target/USB identity changes terminate the lease instead of silently rerouting commands. Matrix requires a matching physical USB MIDI Stadium; Wi-Fi alone must report it unavailable. No generic MIDI sender or client-chosen proxy destinations.

Raspberry Pi AP setup is planned until hardware arrives. Never change this Mac's network or Wi-Fi settings to test AP mode. No claim of Linux/Pi hardware validation from Mac tests. Preserve source credits. Commit related source/tests/docs and push after completed features/builds; no force pushes or binaries in Git.

The Mac app starts the saved Stadium connection once per app launch. A deliberately stopped bridge must stay stopped when its window reappears. First launch may auto-connect only a unique discovery result; do not guess between multiple pedals. Never replay commands after a reconnection.
