# Hardware acceptance and remaining capabilities

No fresh board/camera/controller session was performed. User explicitly selected
“Complete software now; hardware checks later.” Initial ADB daemon startup was denied
by sandbox listener permissions, not a successful enumeration. No absence claim follows.

| Gate | Current evidence / state | Required next action |
|---|---|---|
| VENTUNO Q identity/OS/repository | Prior Phase13 actual board evidence; Phase16 NOT TESTED | Read-only current identity/OS/checkout/dependency snapshot in an isolated validation workspace |
| Actual live RGB→model→tracking | Prior live RGB/CPU evidence scoped to Phases6/7; new runtime NOT TESTED on board | Exact Astra RGB profile readiness then bounded live RGB diagnostic run |
| Recorded RGB→existing detector/tracker | VERIFIED host CPU,30 real pairs,198 detection observations,351 track observations | These are repeated frame observations, not detection accuracy/unique objects |
| Live depth acquisition | Phase13 actual open FAIL; remains BLOCKED | Causally different supported driver investigation, no repeated unchanged SDK initialization |
| Units/registration/clocks/mount/masks | Physical acceptance BLOCKED | Independent Phase14 protocol; legacy metadata cannot fill required contracts |
| Metric association / real hazard intent | Correctly unavailable; no real qualified metric commands | Qualified source/geometry/support and independently labeled evaluation |
| Scheduler→native v4→ACK | TESTED ONLY IN SIMULATION:3 ACKs/40 frames, exact frozen comparison | Real controller receipt is separate from observed vibration |
| Queue/admission/supervision/shutdown | VERIFIED host software tests, including overflow,300ms worker delay and SIGTERM | Target stress/deadline/endurance validation still NOT TESTED |
| USB/BLE physical controller link | Actual adapters implemented; hardware NOT TESTED | Confirm XIAO, firmware/profile/identity/cutoff; supervised handshake/status first |
| Physical one-motor bench | Guard logic tested with virtual pins/approved-capability fixture; NOT TESTED physically | Electrical review and explicit supervised action; measure actual output/current/onset/off |
| MCU/emergency/watchdog/power-cut behavior | Native tests/earlier cross-compiles, no physical proof | External waveform, stall/reset/disconnect/flash persistence tests |
| Power/thermal/enclosure/endurance | NOT TESTED; no verified warning adapter | Instrument supply/currents/temperature/strain relief with actual assembly |
| Live-to-replay abstract equivalence | Frozen synthetic equivalence PASS; real live hardware NOT TESTED | Record equivalent primitive observations and feedback, compare without transport timing claims |
| Camera→vibration latency | NOT TESTED; T8 null | External synchronized sensor/instrument, no inference from software ACK |
| Guidance | BLOCKED; impossible in config/supervisor | Hardware, independent reference/labels, accessibility/ethics and reviewed qualification implementation |

Software demonstration/recorded diagnostics are supported. New target integration and
physical safety acceptance remain open. No participant study, comfort/recognition,
independent real hazard precision/recall, mobility benefit or publication superiority
result is established. This is not yet a physically validated end-to-end navigation aid.
