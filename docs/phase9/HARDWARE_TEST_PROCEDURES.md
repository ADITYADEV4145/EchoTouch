# Deferred hardware acceptance procedures

All rows are NOT TESTED. The user deferred acquiring/adding wearable components.
Do not run uploads or physical self-tests as part of ordinary CI. Obtain explicit
operator authorization for the exact MCU flash and each motor test, after reviewing
HARDWARE_AND_WIRING.md. Supply an approved circuit/profile and record instrument
models, calibration, wiring revision, firmware digest and raw measurements.

| Gate | Procedure | Evidence required |
|---|---|---|
| Unpowered circuit | Count four drivers; check PCB revisions, button pairs, polarity, shorts, mux routes, actual EN access and pulldown | Signed wiring checklist and continuity measurements |
| Logic only | Motors disconnected; current-limited supply, identify USB/MCU, HELLO/status, reset-off line; verify profile register readback and one-hot mux ACKs | Logic trace, rail voltage, no unintended output |
| One motor | Off-body and lowest approved profile; confirm selected motor explicitly; scope EN and motor voltage/current | Actual pulse/onset/off/rating data; no GPIO motor power |
| Four channels | Test masks1/2/4/8 individually, then approved combinations with current margin | Channel map, peak/startup/steady current, measured independence |
| Buttons | Short/long/bounce/both/stuck with active pattern; verify disable and no release-based restart | Button and EN timestamps; status/event IDs/ACKs |
| USB serial | Timestamp dispatch/complete write/MCU acceptance/ACK; at least200 independent command exchanges; distinguish batching and correlated runs | Per-exchange CSV, loss/refusal counts, median/P95/P99; no PTY substitution |
| BLE | Provision private PIN/bond on exact board/host; reject unbonded/wrong-PIN peer; ordered/lost/repeated fragments, notifications, reconnect and ownership | Security log without secrets; actual packet/ACK distribution and RSSI/context |
| Disconnect/reset | Unplug USB, kill host, stop heartbeat, disconnect radio, reboot MCU/host mid-pulse; do not send a manual STOP first | Scope-measured EN/voltage/current stop delay and restart lockout |
| Timing stalls | Inject stuck I²C and suspended main loop; verify timer cutoff and hardware watchdog reset; inject driver error | Instrumented worst case and observed failures, including interrupt masking caveats |
| Power/thermal | All approved combinations/current-limit events; monitor actual supply and driver temperatures | Instrument uncertainty, threshold rationale and trip/recovery behavior |
| Repeated cycles | Planned off-body repetitions and duration, voltage/battery corners, communication outages | Failures and total exposure/cycle counts; bounded duty and no unexpected restart |
| Battery | Verify protection, charger/regulator, capacity, wiring/strain, undervoltage/charge behavior before on-body use | Approved electrical design and measured loads; no unmeasured battery percentage |

For physical tests, predeclare voltage/current/temperature/stop-time acceptance
limits from the exact selected components and approved circuit; none are invented
here. If a limit is exceeded, stop/disable and retain the failed run. Do not replace
a refusal with an apparent successful delivery. Independent bench instrumentation
is needed to distinguish command ACK, electrical onset and mechanical vibration.
Human pattern recognition, comfort, accessible controls and mobility benefit require
a separate co-designed protocol and institutional ethics determination where applicable.
