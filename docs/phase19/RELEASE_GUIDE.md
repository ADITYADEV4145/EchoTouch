# EchoTouch research release guide

Experimental research software; not an independently validated mobility aid. Scope:
offline/native demonstrations and supported read-only diagnostic code. Physical and
participant gates remain NO-GO. This guide neither flashes nor installs/enables a
service, substitutes hardware, approves an assembly or authorizes motor/person exposure.

## Installation and versions

From an isolated checked source checkout, preserve the working pipeline and private
assets. Use Python3.11–3.14 as declared by pyproject, the actual locked uv environment,
a C++17 compiler for native software tests and optional pinned perception/BLE extras.
Record actual interpreter/OS/source/dependencies; architecture alone is not VENTUNO identity.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
uv run --frozen --all-extras python -m phase19.assurance --output results/local/release-audit
uv run --frozen --all-extras python -m phase19.release inspect --output results/local/release-inspect
```

Outputs must be new directories. No camera/model/controller is started by inspect.
Model configuration is YOLOX-Nano ONNX release0.1.1rc0, CPUExecutionProvider,2 threads,
SHA256 c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d;
actual private weights not redistributed. No automatic fallback or accelerator claim.
Firmware protocol v4/native capability1500 is source identity, not a proven installed
MCU. Historical pinned XIAO build: Seeeduino:nrf52@1.1.12,
FQBN Seeeduino:nrf52:xiaonRF52840Sense, CLI1.6.0; five earlier target compile cases
are compile-only evidence. Current installed board firmware/revision remain unknown.
Source/config/firmware files and lock hashes are in the release manifest/version file.

## Explicit release modes, one existing runtime

| Release mode | Existing schema2 route | Current permission |
|---|---|---|
|RESEARCH_SIMULATION|SIMULATION or REPLAY|Offline/native only; no physical output; recorded replay explicitly labeled|
|LIVE_DIAGNOSTIC|LIVE_RGB_DIAGNOSTIC / LIVE_RGBD_DIAGNOSTIC|Read-only RGB code; RGB-D remains blocked before failing SDK; fresh target NOT TESTED|
|BENCH_HAPTIC|HAPTIC_BENCH_TEST|Native status/pulse only in this release; real motor execution blocked|
|INTEGRATED_BENCH|INTEGRATED_BENCH_TEST|Existing native/offline pipeline; no hardware acceptance claim|
|SUPERVISED_RESEARCH|No executable route|Unavailable regardless of config PASS/approval booleans|

Default command is inspect; default startup is diagnostic with no output activation.
No public guidance mode/alias is exposed. Mismatched, dashboard/fault-laden or real
serial/BLE release configs fail before runtime resources. Existing lower-level physical
bench code remains separately guarded/unqualified; the release wrapper grants none.

```sh
uv run --frozen --all-extras python -m phase19.release launch --mode RESEARCH_SIMULATION --config configs/phase16/simulation.json --output results/local/software-disabled
uv run --frozen --all-extras python -m phase19.release launch --mode RESEARCH_SIMULATION --config configs/phase16/simulation.json --operator-enable --output results/local/software-enabled
uv run --frozen --all-extras python -m phase19.release launch --mode BENCH_HAPTIC --config configs/phase16/haptic_bench.json --operator-enable --native-pulse 0 --output results/local/native-bench
uv run --frozen --all-extras python -m phase19.release launch --mode INTEGRATED_BENCH --config configs/phase16/integrated_bench.json --operator-enable --output results/local/native-integrated
```

These commands run software/native callbacks, not motors. No implicit bench self-test;
pulse needs both explicit enable and channel. Reconnection never creates permission.
The five-mode layer delegates to the existing Coordinator; no new scheduler/safety authority.

## Actual assembly (BLOCKED)

Camera near cane handle, VENTUNO Q carried separately, cable between, wireless wristband.
Preserve cane grip/tip/sweep/folding/emergency handling. Actual masses/diameter/angle/
clearance/strain/connector/fan envelopes must be measured before CAD/manufacture/handling.
Use [Phase17 measured-build constraints](../phase17/MECHANICAL_AND_MOUNT.md).
Confirm actual XIAO Sense and four drivers; photos support four motors, at least two
DRV2605L packages, one TCA9548A and two buttons. Mux is not a driver; no substitution.

Keep power absent during inventory/polarity/continuity/short/contact/pull-up inspection.
Candidate3.3V I²C wiring/one-driver-per-mux-channel is in
[Phase15 BOM/wiring](../phase15/BOM_AND_ELECTRICAL.md). Motor H-bridge OUT− is not ground;
DRV INT is not a cutoff enable. Reviewed independent motor-energy isolation/back-power,
protected supply/charger/regulator/fuse/connectors and current/thermal limits are missing.
Do not power four motors from an assumed MCU regulator. Battery/certificates/runtime
are unqualified; no arbitrary battery is recommended. Follow Phase17 power/cable plans.

## Firmware flashing guide — future manual action only

No upload is performed or automated. Before any upload: responsible operator authorizes
exact dry-run target/image, confirms current MCU revision/FQBN/USB identity, removes
motors/battery, reviews source/pinned core and independently verifies safe power setup.
Use a new build directory; never upload compile-only storage/BLE-pin/no-actuation test
fixtures or a physical macro build without completed electrical qualification.

1. Inspect actual CLI/core inventory and verify the pinned installed core; no automatic
   update. Compile the default USB dry-run sketch at firmware/phase15/wearable, with
   exact FQBN and source/config hashes; review every build property/output artifact.
2. Stop other port owners. Confirm the specific board/port and correct bootloader
   workflow with official exact-device docs. A previously known port name is not identity.
3. Only after that separate authorization, the manual upload command has the form:
   `arduino-cli upload --fqbn Seeeduino:nrf52:xiaonRF52840Sense --port CONFIRMED_PORT --input-dir REVIEWED_USB_DRY_RUN_BUILD`.
   Placeholders are deliberately unresolved; no usable upload target is selected here.
4. Instrument reset/boot/buttons/status and independent cutoff with output/motors absent,
   then approved off-body physical profile/testing only after Phase15/19 gates. Record
   actual installed firmware hash/boot/session and physical output-off proof.

This guide is not authority to commission keys, flash physical firmware, charge cells,
attach to skin or declare persistent emergency behavior verified. Those remain blocked.

## Calibration and diagnostics

Genuine Astra depth still fails prior Device::open; do not rerun the unchanged SDK and
call a timeout progress. Resolve causally supported driver compatibility first. Then
use Phase14 independent targets/ranges, units/invalid masks, registration/extrinsics,
clock mapping, mount/reinstall and motion uncertainty protocol. Null/pending profile
or confidence is not a calibration certificate; no bounding-box distance shortcut.

Later read-only target commands (NOT RUN now):

```sh
uv run --frozen --all-extras python -m phase16.tools readiness --config configs/phase17/live_rgb_observational.json --output results/local/target-readiness
uv run --frozen --all-extras python -m phase19.release inspect --mode LIVE_DIAGNOSTIC --config configs/phase17/live_rgb_observational.json --output results/local/live-inspect
uv run --frozen --all-extras python -m phase19.release launch --mode LIVE_DIAGNOSTIC --config configs/phase17/live_rgb_observational.json --output results/local/live-diagnostic
```

Review actual device/source/model/sensor mapping/permissions first; no guidance, output
transport or hidden activation. Static preflight is not physical identity/stream proof.
Power/thermal limits require actual mapped sensors and independent probe agreement.

## Failure recovery

Operator stop/interrupt revokes permission and closes the owned runtime. Critical faults
latch; a new inspected/reviewed session is required. Native watchdog/source expiry/STOP
are software proof only. Physical faults require external output-off confirmation and
independent isolation if STOP/radio/OS fails. Preserve bounded logs, inspect unpowered,
resolve cause, invalidate affected calibration/assembly and requalify before explicit
re-enable. Never silently retry or replay motor commands after reconnect/reboot.

## Reproduce experiments / release

```sh
uv run --frozen --all-extras python -m phase19.verify --output results/local/software-assurance
uv run --frozen --all-extras python -m phase16.verify --recording --output results/local/runtime-regression
uv run --frozen --all-extras python -m phase4.regression --output results/local/historical-regression
uv run --frozen --all-extras python -m phase19.package --output results/local/research-release
```

Recorded regression requires existing private licensed data/pinned model, no downloads.
[Phase18 protocol/replay instructions](../phase18/REPRODUCE.md) reproduce all2400
synthetic configurations and adverse results. User/model/hardware effectiveness is not
established by them. Release ZIP includes own source/docs/small reports; large raw
synthetic archives are explicitly referenced by repository path/SHA256. No private
images, identifiable recordings, model/SDK binaries, secrets, passkeys or actual consent
records are included. Institutional materials stay drafts; no service installed/enabled.

The ZIP is not a standalone replacement for the full repository. Start from the
recorded Git parent checkout, verify/overlay the included measured source snapshot
and repository documentation, and verify external artifacts by hash. Full historical
checks/tests need that checkout and their referenced assets. Private optional assets
remain absent unless legitimately installed; no download or fabricated fallback is
performed. A dirty-parent snapshot is explicit provenance, not a clean-release claim.
