# Prioritized remaining-work register

All items OPEN unless marked software-only completed in TEST_RESULTS.md. The accompanying
[29-row CSV](evidence/requirements.csv) gives subsystem-level traceability and historical
receipts. Priority is dependency order, not a quantitative risk probability. Suggested
responsibilities are roles, not assigned people or an agreed schedule. No dates invented.

| ID | Remaining work / responsible role | Dependency | Objective closure evidence |
|---|---|---|---|
| A1 | Reconcile current board SKU/revision/OS, exact USB identities, SDK/binary/config/firmware history — integration lead | Lab device access | Private read-only inventory, hashes, reviewed redacted receipt |
| A2 | Resolve privileged Device::open failure — driver lead/vendor | A1, causally new supported pairing/diagnosis | Bounded open→stream→nonempty raw depth→clean stop; failed trials retained |
| A3 | Qualify raw frame metadata/sentinels/scale and disconnect behavior — vision lead | A2 | Raw stride/dtype/scale/invalid tests and finite/nonconstant frames; genuine cable-loss/recovery, not enumeration |
| B1 | Intrinsic/stereo/registration collection — metrology lead | A3, surveyed fixture | Session-disjoint fit/held-out residuals, masks/occlusions/resolution checks |
| B2 | Physical range/repeatability/material/lighting envelope — metrology lead | B1 | Independent traceable reference, raw errors/failures per range/session; reviewed tolerances before acceptance |
| B3 | External clock and drift/sync bounds — metrology lead | A3 | Named clocks and independently timed events, drift/jitter/offset uncertainty with tested validity duration |
| B4 | Mount/body/cane transforms and motion invalidation — mechanics/vision leads | B1–B3,E1 | Measured transforms and perturbation tests; moving-camera predictions abstain without validated compensation |
| B5 | Integrate qualified metrology into live runtime — software lead | B1–B4 accepted | Narrow reviewed adapter change, no fabricated profile authority, source/clock/mount invalidation regressions |
| C1 | Confirm exact MCU/four drivers/mux/motors/buttons and pin/address map — embedded lead | Unpowered inventory | BOM/photo/continuity/voltage/current datasheet reconciliation; missing parts acquired by user |
| C2 | Engineer power protection/common cutoff and back-power isolation — electrical lead | C1 | Reviewed schematic and independently measured off-state at MCU hang/reset/disconnect |
| C3 | Build/flash reviewed default-off USB diagnostic image — embedded lead | C1–C2, explicit lab procedure | Installed identity/build hash and observed no-startup-energy; compile-only evidence insufficient |
| C4 | One channel then four-channel instrumented actuation — embedded lead | C3 | Voltage/current/waveform/vibration timing and correct mapping; thermal/duty/continuous bounds |
| C5 | Physical buttons, emergency/cutoff/persistence/power interruption — reliability lead | C4 | Measured stop limits, stuck/bounce/reboot/journal corruption trials, independent cutoff despite software hang |
| C6 | Real secured BLE/BlueZ and body/RF/reconnect — wireless lead | C4–C5 | Bond/MITM/refusal tests, measured packet loss/latency, no replay/rearm on reconnect |
| C7 | Pattern semantics/recognition/comfort/accessibility — accessibility lead | G approval and accepted C/D/E bench | Independently collected responses; no current recognition or comfort claim |
| D1 | Reconfirm current target install/locked runtime/CPU provider — deployment lead | A1 | Versioned isolated checkout, native/recorded regressions, supported runtime and exact paths |
| D2 | Validate actual service user/device/library/output rights — deployment lead | D1 | Linux syntax plus dry diagnostics, SIGTERM/restart/owned-worker cleanup under real service sandbox; no autoactivation |
| D3 | Implement/review qualified live sensor→transport bridge — integration lead | B5,C6 | Controlled permission/freshness/clock/source gates and explicit enable; no blanket gate bypass |
| D4 | Measure T1–T8 exposure→vibration latency — instrumentation lead | D3 | Independent synchronized onset sensor, raw matched IDs, misses/percentiles/sample denominators; ACK separate |
| D5 | Physical fault campaign — reliability lead | D3–D4 | Camera/RF loss, stale packets, host/MCU stall, overload, power/reset; measured off-state and no automatic resume |
| E1 | Actual dimensions/mass/clearance/CAD/cable/optics review — mechanical lead | Actual assembly | Dimensioned fit and serviceability/strain/snag/grip/balance trials; VENTUNO separately carried unless re-reviewed |
| E2 | Protected power, startup/inrush/runtime/noise budget — electrical lead | C2,E1 | Independent voltage/current/energy logs including all loads; protection/charging verified |
| E3 | Thermal/enclosure and target sensor-label qualification — reliability lead | E1–E2 | External probe plus named target channels, predeclared ambient/load limits and unavailable-sensor faults |
| E4 | Assembly endurance and repeated maintenance/recovery — reliability lead | D5,E1–E3 | Approved intended-use duration, multiple sessions, no unaccounted dropouts/leaks/overheat; cable/mount inspections |
| F1 | License/source/coverage manifest and real annotation pilot — research lead | Eligible data/privacy | Independent double review, disagreements/ambiguity, episode/onset/direction definitions and association provenance |
| F2 | Freeze independent recording/session/site splits and hypotheses — research lead | F1 | No frames/shared recordings/sites leaking across splits; calibration/development separate; frozen analysis |
| F3 | Matched real-data baselines/ablations and uncertainty shift — research lead | F2, B qualification for physical claims | Same input events, all methods/failures, unit=recording/session; no pseudo-replication |
| F4 | Notification burden and long-sequence sensitivity — research lead | F2 | Sustained real-duration rates without budget reset artifact; misses+late+false+redundancy+conditional latency |
| F5 | Independently review failures/calibration/novelty — research lead | F3 | Human-reviewed causes, subgroup coverage-risk, prior-work comparison; narrow claims if novelty absent |
| F6 | Complete manuscript/results/reproducibility review — authors | F3–F5 | Evidence-supported prose, failed experiments retained, lawful asset retrieval instructions; no invented outcomes |
| G1 | Confirm PI/institution/office/custodian and jurisdiction — PI/user | User/institution | Named accountable people and written review determination; currently TBD |
| G2 | Finalize accessible consent/recruitment/accommodations/data/compensation — PI/accessibility lead | G1 | Institutional review and accessible feedback, retention/access/withdrawal/incident procedures |
| G3 | Independent hardware safety review and stationary study authorization — PI/reviewers | C/D/E accepted,G2 | Written determination and scoped protocol; no self-exemption |
| G4 | Supervised stationary pilot; mobility only under separate reviewed scope — study team | G3 | Actual participant data, support/stop plan/adverse events; demo is not benefit |
| M1 | **COMPLETE for scoped host corpus:** Linux ASan/UBSan and negative control; macOS timeouts retained — software lead | CI dc065d2 | v3/v4 exit0, deliberate heap-overflow diagnostic exit1; vendor SDK/MCU HAL and broader corpus excluded (M2) |
| M2 | Broaden sanitizer corpus to valid authorized patterns and SDK boundary with genuine supported SDK — software/driver lead | M1,A2 | Coverage-defined sanitization tests; no memory-safety proof from malformed-only corpus |
| M3 | Pin/check target toolchain/dependencies and deployment release — deployment lead | D1 | Isolated frozen sync/build, recorded actual OS/compiler/SDK/firmware/model versions; board environment not silently upgraded |
| M4 | Longer continuous sensor/inference resource campaign — reliability lead | A/D hardware availability | Current RSS/FD/owned workers/queues/system resource sensors and explicit unavailable readings; five-minute lifecycle screen is narrower |
| M5 | Formal release review and all evidence receipts — integration lead | Required A–G for claimed scope | Reconcile remaining rows, independent signoffs and allowed-mode review; no software count substitutes for hardware |
