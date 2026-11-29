# Wristband inventory and electrical review — NOT APPROVED

This updates the current wristband plan; it does not supersede historical photo/UNO
records as though equipment had been newly inspected. No purchase or substitution.

| Item / part | Required | Evidence of availability | Supply/current/interface | Assembly/review requirement |
|---|---:|---|---|---|
| Seeed XIAO nRF52840 Sense, exact revision TBD |1|Unconfirmed/deferred|3.3V GPIO; USB-C/BLE; actual board current unmeasured|Confirm original Sense, not substitute Plus/UNO pinout; inspect schematic/revision |
| Adafruit PID1201 ERM disc |4|4 distinct photographed packages; not electrically verified|Rated2.5–3.8V; vendor typical60mA at3V; two wires|Measure each lot/start/stall current; identify polarity; no direct GPIO |
| Adafruit PID2305 DRV2605L |4|At least2 packages; complete4 not confirmed|Breakout3–5V,0x5a, RTP I²C; own current TBD|Need4 distinct working boards; one per mux channel; no exposed EN established |
| Adafruit PID2717 TCA9548A |1|1 photographed package|3–5V breakout, default0x70; I²C|Use3.3V logic; A0–A2 low; downstream driver pullups |
| Two tactile buttons, part TBD |2|2 photographed|Active-low3.3V input; negligible pullup current|Continuity-map contact pairs; four legs are not four contacts |
| Protected rechargeable1S pack, part/capacity TBD |1|None confirmed|Cell charge/discharge/peak limits unknown|Require documented overcharge/undervoltage/overcurrent/short protection and keyed polarity |
| Charger/power-path, exact part TBD |1 assembly|None qualified|Must match cell; XIAO onboard charger is not proof of pack protection or power-path sharing|Check exact Sense revision, charge current, USB/battery coexistence; avoid parallel chargers |
| Regulated driver rail, part TBD |1|None confirmed|Proposed3.3V supply; current rating must cover measured peak plus margin|Do not assume XIAO3V3 can power four motors |
| Independent fail-off cutoff, part/circuit TBD |1|Missing/unqualified|3.3V enable; load/return/back-power topology unresolved|Must cut motor energy despite I²C/MCU stall; PID2305 INT is not EN |
| Short protection/fuse/current limiter, part/rating TBD |1|None confirmed|Select from actual peak, wire/connector and cell limits|Typical motor current cannot determine fuse trip rating |
| Keyed connectors/wire/decoupling, parts TBD |As harness requires|Not confirmed|3.3V logic, measured supply/return peak current|No unkeyed battery reversal; labeled channels, insulated solder joints |
| Main power switch, part TBD |1|Not confirmed|Must interrupt battery path at measured load|Accessible, prevents unintended charging/backfeed |
| External cutoff pulldown, nominal10kΩ candidate |1|Not confirmed|Ensures fail-off during reset only with selected compatible circuit|Review actual input leakage/threshold; not a validated circuit |
| Enclosure/strap/strain relief |1 set|Not confirmed|No electrical interface|Skin insulation, cable retention, service access, battery swelling clearance |

Official sources checked for this phase:
[Seeed exact-series workflow/pinout](https://wiki.seeedstudio.com/XIAO_BLE/),
[Seeed battery caution](https://wiki.seeedstudio.com/battery_charging_considerations),
[Adafruit motor](https://www.adafruit.com/product/1201),
[driver breakout pinout](https://learn.adafruit.com/adafruit-drv2605-haptic-controller-breakout/pinouts),
[mux pinout](https://learn.adafruit.com/adafruit-tca9548a-1-to-8-i2c-multiplexer-breakout/pinouts),
[TI DRV2605L datasheet](https://www.ti.com/lit/ds/symlink/drv2605l.pdf).
Chip VDD2–5.2V is not a replacement for breakout3–5V requirements. Driver supply
pullups follow VIN; keep proposed logic/driver bus3.3V, not raw4.2V cell or USB5V.
Manufacturer battery ADC/charge cautions depend on revision; no ADC/battery percentage
code is enabled. Present telemetry is explicitly unknown.

## Wiring table (candidate; do not energize)

| XIAO / node | Destination | Condition |
|---|---|---|
| D0 | Status button→GND | INPUT_PULLUP; continuity-confirmed contact pair |
| D1 | Cancel/emergency button→GND | INPUT_PULLUP; long/both/stuck latch; not power cutoff |
| D2 | Reviewed independent cutoff control | LOW=off; missing topology blocks physical build |
| D3 | TCA RST | Active-low; not a motor-energy cutoff |
| D4/SDA, D5/SCL | TCA upstream SDA/SCL | Official variant;3.3V pullups verified on actual assembly |
| TCA SD0/SC0 … SD3/SC3 | Four separate DRV SDA/SCL pairs | Select one-hot1,2,4,8; deselect0 after each transaction |
| Regulated driver supply/GND | Four DRV VIN/GND and mux VIN/GND | Shared reference, appropriately routed motor return; budget unknown peak |
| Each DRV OUT+/OUT− | Corresponding ERM wires | H-bridge output; never ground OUT− or connect to GPIO |
| Protected cell/switch/protection/regulator | Approved supply topology | Exact schematic/parts and polarity review required first |

```mermaid
flowchart LR
  CELL[Protected cell] --> SWITCH[Power switch and short protection]
  SWITCH --> POWER[Reviewed charger and regulated rails]
  POWER --> MCU[XIAO Sense]
  POWER --> CUT[Independent fail-off cutoff: unresolved]
  CUT --> DRIVERS[Four DRV2605L channels]
  MCU -->|3.3V I2C| MUX[TCA9548A]
  MUX -->|one-hot channels 0..3| DRIVERS
  DRIVERS --> MOTORS[Four separate ERM motors]
  BUTTONS[Two active-low buttons] --> MCU
```

This is a connection diagram, not an approved schematic. Cutting driver VIN while its
I²C pins remain powered may back-power the chip; the cutoff/isolator/reset topology
must resolve that before physical mode. The HAL assumes a reviewed fail-off actuator
permission input, not that PID2305 exposes EN. Do not wire D2 to INT as a substitute.

## Power budget

At vendor typical3V/60mA, four motors alone imply240mA and0.72W when simultaneous.
That is a nominal reference, not peak, regulator input or a measured maximum. Four-
channel patterns are possible. MCU/radio,4 driver quiescent currents, mux, losses,
startup/stall, USB interaction and cell limits remain unmeasured. Firmware restricts
aggregate requested on-time≤400ms/1000ms, but software duty cannot size a fuse/cell
or prove motor voltage/temperature. No battery lifetime estimate is defensible yet.
Rated/clamp registers and RTP waveform voltage/current must be measured before approval.

## Unpowered bring-up order and inspection

1. Count actual boards and read labels/revisions; confirm missing MCU/two extra drivers/
   power/cutoff parts. Check solder bridges, damage and connector orientation.
2. With every supply removed, continuity-map buttons, ground, power polarity and isolated
   mux channels; check no rail/OUT short. Verify planned pull-up rails and reset pulldown.
3. Draw/review the exact power/cutoff/back-power schematic and measure/specify current
   limits. Resolve battery/charger/USB reverse-current behavior and thermal enclosure.
4. Only after separate explicit authorization: flash a dry-run image with motors absent;
   test enumeration/buttons/zero-output. Then review a physical profile and one off-body
   motor on a current-limited bench, before four-channel/BLE/battery/on-body trials.

Any unexplained heating, unexpected rail, missing driver, reset loop, current spike,
nonzero RTP at idle or inaccessible emergency/power control stops bring-up.
