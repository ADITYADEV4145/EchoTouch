# Controller safety and two-button behavior

## State and output invariants

Boot→disarmed/startup lockout (at least1s). HELLO negotiates a fresh session but
never enables. Explicit ENABLE requires released buttons, no latched fault and
physical-ready OR dry-run. A successful ENABLE clears any old pattern. Status/event ACK/cancel do not renew
the source lease. START requires enabled state, current identity/sequence,
fresh deadline and valid limits. Shutdown/disconnect/STOP, new HELLO, invalid input,
source expiry, driver failure and controls remove output. No button ever enables.

The existing native Wrist timer and conservative400ms aggregate active-time/1s
ledger are reused, with opt-in v3 mask/duration overrides; default v2 behavior is
unchanged. v3 further reserves full requested duration against the current ledger.
Counting any active motor as active time conservatively bounds each individual
channel; it does not bound total current or validate four-motor simultaneous loading.
Maximum single pattern150ms, double pattern240ms; requested shorter limits truncate
execution. Off intervals in double patterns remain off. Successful equal/lower
priority requests cannot preempt; higher priority can cancel/replace. After ordinary
completion,200ms start cooldown applies. No queued actuation is retained.

A missed active-control tick>20ms disables in the native logic. Long unobserved
intervals that clear the legacy duty ledger add a new1s lockout; session resets do
not erase recent duty. Button events are bounded to8; overflow or unacknowledged
retry exhaustion disables. Boot/session/event counters never silently wrap into
replayable IDs. New sessions require a fresh explicit enable, never an old ACK.

The MCU project uses a TIMER4 ten-millisecond interrupt: active output receives a
two-tick permit, and lack of main-loop renewal lowers shared EN and latches a fault.
STOP lowers EN before I²C transactions. A separate roughly500ms hardware watchdog
resets the MCU if the main loop stops feeding it. Shared EN needs an external10k
default-off pulldown through boot/reset. Interrupt latency, GPIO cutoff, watchdog,
reset and physical motor coast-down have **not** been measured. Interrupt masking,
stack faults, missing EN access or incorrect wiring can invalidate these intended
bounds. They are firmware design mechanisms, not qualified safety guarantees.

Driver initialization stays behind compile/electrical gates. It checks selected
chip IDs, sets ERM/RTP/profile, one-hot-selects mux channels and fails on I²C error.
The motor HAL and its independent cutoff require bench fault injection; no real
I²C operation was executed in this phase. No automatic source decision is connected
to this transport; Phase8's unavailable RGB geometry cannot arm these motors.

## Configurable pin map, fixed conservative button actions

D0/D1 can be remapped in config.hpp after pin audit. Semantic behavior is intentionally
fixed in this version; arbitrary action remapping requires revalidation.

| Input | Behavior | Event kind |
|---|---|---:|
| Status short press/release<800ms | Request non-actuating device/host status; does not replay an old hazard |1 |
| Cancel stable press | Cancel/disarm immediately in virtual/device control time |2 |
| Either hold≥800ms | Disable; require release, new HELLO and explicit ENABLE |3 |
| Both stable pressed | Disable with same release/renegotiation lockout |4 |
| Either held≥5s | Stuck-button event once per hold; remain disabled |5 |

Active-low INPUT_PULLUP; stable transition requires30ms. No short action is emitted
following a long press. Release does not enable, and a held button prevents ENABLE
or HELLO. Cancel short press always disarms. These thresholds are design values,
not validated accessibility choices. The firmware polls controls before incoming
commands, but actual debounce/response timing is unmeasured.

Each event has a32-bit ID and explicit EVENT_ACK. Only the oldest event is sent,
with up to3 transmissions spaced≥100ms, then lockout. Host deduplicates64 recent
IDs per session and acknowledges through the same one-in-flight command API.
Event ACK never enables output or refreshes source evidence. Controllers must be
polled/serviced by an application; this library does not claim autonomous background
button delivery to a nonexistent navigation application.

## Small vocabulary

Existing pattern IDs:1 left(mask1,150ms),2 right(mask8,150ms),3 front(mask6,150ms),
4 attention(mask9,two80ms pulses with80ms gap),5 unavailable(mask15,same double shape).
All use bounded abstract intensity; electrical amplitude calibration is pending.
The masks/timings are logical concepts and do not establish perceptual distinction.
Ready and user-requested status currently use status packets rather than inventing
additional tactile patterns. No on-body recognition, comfort or user-study claims.

Bench mode additionally permits one-hot60ms test pulses (maximum100ms) through
pattern1/flag1. CLI defaults to virtual/read-only. A physical self-test additionally
requires controller physical-ready, `--electrical-approved`, `--self-test`, an
explicit selected motor and an interactive exact confirmation. Those operator
flags record intent; they are not substitutes for the electrical checklist.
