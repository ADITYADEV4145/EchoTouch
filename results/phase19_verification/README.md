# Software-only release verification

503 supervisor role/state/fault controls, six compiled native decision-core checks
and four release-wrapper sessions. No physical motors, camera/radio capture, person
or institutional approval. All logical output values refer to virtual callbacks.

`source/` is the exact measured source snapshot and dirty parent environment.
`supervisor.json` explicitly states revoked-operator assumptions; actual Coordinator
revocation is tested separately by existing runtime fault controls. `native.json`
tests boot/expiry/lease/STOP/watchdog/disconnect/emergency reboot; not a hardware cutoff.
`default/` starts without activation; enabled/haptic/integrated are software-only.
No core.so, model weights, firmware binary or real recording is published.

Fresh full suite685 pass/4 physical skips and later52-case evidence-binding recheck:
docs/phase19/evidence/checks.json. Publication source may differ only in final evidence
reference bindings; source-scopes.json records both identities.
