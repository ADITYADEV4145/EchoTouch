# Hardware audit and conditional bench wiring

Reviewed November28,2026. The user explicitly requested completing software without
the wearable components; they will be added later. No XIAO, new driver inventory,
electrical circuit or battery was discovered/qualified in this phase. The existing
VENTUNO Q/Astra results retain their earlier scope; no new connection is claimed.

## Inventory and exact development target

Photographs/Phase5 inventory support four PID1201 motors, at least two distinct
PID2305 driver packages, one PID2717 mux and two switches. The mux is not a third
driver. Four individual DRV2605L channels require four verified driver boards;
the remaining quantity is unresolved. XIAO nRF52840 Sense is the **selected firmware
target**, not confirmed present. No silent substitution with UNO Q/VENTUNO Q GPIO.

[Seeed's official guide](https://wiki.seeedstudio.com/XIAO_BLE/) distinguishes its
nRF52 and mbed cores and recommends the former for BLE. This project actually
cross-compiles for `Seeeduino:nrf52:xiaonRF52840Sense`, Seeed nRF52 core1.1.12,
Arduino CLI1.6.0, C++17. USB uses bundled TinyUSB; BLE uses bundled Bluefruit and
SoftDevice S1407.3.0. No ArduinoBLE/mbed/UNO sketch compatibility is asserted.
The host interface is portable Python on the edge computer; changing the Linux
host does not change MCU pins. Existing UNO Q ADB virtual support is preserved.

## Proposed wiring — not an approved assembled circuit

| MCU / net | Connection | Required verification before power |
|---|---|---|
| XIAO USB-C | Host USB data connection; USB CDC115200,8N1 | Exact board/bootloader identity; no motor load through an unqualified USB rail |
| D0 / P0.02 | Status button to GND; INPUT_PULLUP, active low | Check switch contact pairs and debounce; do not connect5V |
| D1 / P0.03 | Cancel button to GND; INPUT_PULLUP, active low | Independent physical response and stuck-input tests |
| D2 / P0.28 | Shared normally-off driver enable/cutoff; external10k pulldown | **EN access is not verified on actual breakouts. Do not connect to IN/INT.** Verify chip EN/testpad or redesign cutoff before physical build |
| D3 / P0.29 | TCA9548A RESET, active low | Confirm voltage and reset pull-up; default dry build holds mux reset low |
| D4 / P0.04 | Mux upstream SDA | Verify all pull-ups go to3.3V and rise time/loading |
| D5 / P0.05 | Mux upstream SCL |100kHz initially, confirm board variant and continuity |
| Mux A0/A1/A2 | GND for0x70 | Address straps checked unpowered |
| Mux SD0/SC0 | Driver0 SDA/SCL at0x5a | Logical motor mask1 |
| Mux SD1/SC1 | Driver1 SDA/SCL at0x5a | Logical motor mask2 |
| Mux SD2/SC2 | Driver2 SDA/SCL at0x5a | Logical motor mask4 |
| Mux SD3/SC3 | Driver3 SDA/SCL at0x5a | Logical motor mask8 |
| Each motor pair | Its own driver OUT+ / OUT− | Neither output goes to GND or MCU GPIO; confirm ERM polarity/ratings |
| Grounds | Common MCU/mux/driver/supply ground | Current return routing and connector rating |
| Logic/driver supply | Proposed regulated3.3V with independent adequate current supply | Do not assume XIAO regulator has motor-current headroom; prevent regulator paralleling/backfeed |
| Battery | None specified for this bench milestone | Protected cell, charger, regulator, isolation and fuse/current limit not qualified |

These pins are ordinary exposed GPIO in the [official XIAO pin map](https://wiki.seeedstudio.com/XIAO_BLE/);
they avoid reset, USB, internal microphone/IMU and NFC pins. Pin **names** D0–D5
are used rather than assuming a different core's Arduino numbering.

The [Adafruit driver guide](https://learn.adafruit.com/adafruit-drv2605-haptic-controller-breakout/pinouts)
documents fixed address0x5a and10k SDA/SCL pull-ups to VIN. Its current pinout does
not establish accessible EN on the photographed PCB revision. This is a blocking
cutoff-wiring question, not an optional detail. The firmware assumes independently
controllable enable that defaults off during reset and I²C failure. If that cannot
be wired, do not enable the physical build; approve a power-gate design and revise
initialization/driver HAL accordingly. No such component is assumed in inventory.

The [mux guide](https://learn.adafruit.com/adafruit-tca9548a-1-to-8-i2c-multiplexer-breakout/pinouts)
documents channel isolation and address straps. Firmware selects exactly one channel,
writes/reads the driver, then deselects. Parallel identical-address channels are
never selected. Four channel writes are sequential; onset simultaneity is unmeasured.

## Power, driver profile and remaining gates

[Adafruit PID1201](https://www.adafruit.com/product/1201) specifies a2.5–3.8V rated
range and about60mA at3V. Four nominal motors therefore suggest240mA **before**
startup/stall margin, drivers and MCU; that arithmetic is not a supply qualification.
Stay within the motor's rated range despite broader product examples. Never drive
motors directly from GPIO. Check exact lot/startup/stall current, voltage under load,
local decoupling and heat before sizing a supply.

[TI DRV2605L](https://www.ti.com/lit/ds/symlink/drv2605l.pdf) is the register authority.
Physical HAL checks device ID, configures ERM/RTP and requires separately approved
rated/clamp register values; no numeric motor profile is supplied or inferred from
an abstract intensity byte. The fixture build uses zero values solely for type
checking and unconditionally disables actuation. No battery percentage, power or
temperature sensor is fabricated; protocol status explicitly marks battery unknown.

Required before physical enable: exact PCB revisions and four-driver count; cutoff
access and reset-off behavior; regulated rail/current margin; pull-up/ground QA;
approved rated/clamp profile and motor voltage; fault injection; independent off
measurement; explicit operator authorization. Compile success does not close any gate.
