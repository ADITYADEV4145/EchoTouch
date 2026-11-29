# Power architecture and thermal qualification plan

Physical status: BLOCKED / NOT TESTED. No battery, power supply, polarity or enclosure
is approved by this document. Do not wire to a USB descriptor's allocated current as
though it were measured consumption.

## Verified documentation and unresolved supply identity

Official [VENTUNO power specification](https://docs.arduino.cc/tutorials/ventuno-q/power-specifications)
and [user manual](https://docs.arduino.cc/tutorials/ventuno-q/user-manual), checked
2026-11-28, distinguish USB-C sink from source: sink requires PD above5V (9–20V,
up to3A); source mode is5V/3A. A 5V-only host connection is not an approved board input.
The power tutorial describes7–24V barrel/screw inputs, barrel maximum5A, screw maximum10A,
and recommends60W-or-greater capacity for heavy combined loads, with12V/5A or24V/3A
examples. These are manufacturer limits/recommendations, not measured EchoTouch demand.
Search/product-summary5V descriptions are insufficient for selecting a sink supply.
Confirm actual PCB revision/input labeling, connector polarity, PD contract and manual
against the delivered hardware before connecting any new supply. No blind source switch.

The tutorial specifies active heatsink/fan cooling and an operating range of−10..60°C.
This is not a die-temperature, enclosure-surface or skin-contact threshold. No60°C CPU
limit is copied into software. Fan functionality and enclosure flow must be measured.
The board's documented INA232 Linux hwmon readings are possible instrumentation, not
evidence that a particular target image exposes that driver or that its scaling is right.

## BOM and domain budget

| Domain/component | Available evidence | Required measurement / unresolved item |
|---|---|---|
| VENTUNO Q, carried | Prior board evidence in Phase13; exact current assembly not inspected | Idle/startup/stream/inference/full-runtime input V/A/W; input source/model and fan revision |
| Astra Pro camera | Prior depth2bc5:0403/UVC2bc5:0501; depth open FAIL | Camera label/connector, USB lead/hub, negotiated speed and measured peak/current |
| Compute battery/source | None qualified | Exact model, output profiles, transient response, protections, certificates and cable ratings |
| Wrist XIAO nRF52840 Sense | Unconfirmed/deferred | Exact revision, MCU/BLE/charger idle/peak, battery/USB coexistence |
| Four PID1201 ERMs | Four distinct photographed packages | Individual start/steady/stall waveform and temperature, lot and polarity |
| Four PID2305 DRV2605L | At least two packages; four not confirmed | All four working drivers, supply and H-bridge waveform, quiescent/peak |
| PID2717 TCA9548A | One photographed package | Pull-up rails, channel map, idle and switching consumption |
| Two buttons | Two photographed | Contact pairs, accessible mounting, stuck/control behavior |
| Protected wrist cell/charger/regulator/cutoff/fuse/switch/harness | Missing/unqualified | Reviewed schematic and actual ratings; back-power and independent motor-energy cutoff |

Historical photographs do not prove current counts or board revisions. Retain
[Phase15 exact candidate wiring and electrical cautions](../phase15/BOM_AND_ELECTRICAL.md).
Do not connect motors directly to GPIO, feed four motors from an assumed MCU regulator,
connect OUT− to ground, or mistake DRV INT for an enable pin. No alternative MCU/camera
or unconfirmed component is silently substituted.

Separate compute-input and wrist-input budgets. Board input may already include camera
USB consumption; sum only non-overlapping domains. Characterize regulator losses and
source efficiency instead of adding rail watts twice. Integrate same-domain V/I/power
traces with meter bandwidth, uncertainty and timestamps; sampled peak is not startup
transient peak. `phase17.tools power` rejects mixed domains and gaps and intentionally
returns no battery-runtime extrapolation. Capacity in mAh alone cannot select a pack.

Battery acceptance needs exact protected-pack datasheet, cell/charger chemistry and
charge voltage/current match, discharge/short/temperature protections, keyed polarity,
power-path/reverse-current behavior, independent physical power control and relevant
safety/transport conformity evidence for the actual product (including applicability of
IEC62133-2/UN38.3 documentation where relevant, not an assumed mark). No certificate,
battery part or runtime is verified here. Obtain supplier documents and review scope.

## Measurement sequence and safe shutdown

Start with existing known setup read-only, no source modification. After reviewed supply
and unpowered polarity/short checks, instrument at source and camera/wrist branches.
Record meter model/calibration, sampling/bandwidth, leads, voltage droop, inrush, steady
load and peak; compare against connector/lead/regulator limits at temperature with margin.
Do not hot-switch DC sources under heavy load. Loss/undervoltage warnings revoke runtime
output; orderly OS shutdown must precede intentional compute supply removal. Software
cannot guarantee orderly shutdown on abrupt battery loss. Physical power isolation must
work independently of Linux/I²C/BLE; test it externally before motors/on-body work.

## Thermal report protocol

Physical thermal results: NOT TESTED; ambient, surface/die maxima, throttling and
performance degradation all unknown. Instrument idle, sustained RGB, inference, full
diagnostic runtime and approved charging conditions separately. Log firmware/OS/governor,
fan/heatsink, enclosure orientation, airflow, ambient and case/contact probes; preserve
exact thermal-zone names and sensor units. Map trip points and throttling indicators to
manufacturer-supported semantics before accepting limits. Frequency alone is not proof
of throttling; cooling-device state alone is not a measured surface temperature.

Compare equal-workload open/closed enclosure sessions, with recovery between sessions.
Predeclare allowed ambient/contact/component limits from actual materials/manufacturer/
review, stop limits and measurement uncertainty. Stop on fan failure, warning, unexpected
heat/current, odor, swelling, reset or telemetry loss. Short host software runs cannot
validate the enclosure, charging safety or thermal endurance.
