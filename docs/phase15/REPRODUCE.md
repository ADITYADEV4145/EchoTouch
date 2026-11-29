# Build and test without physical output

Pinned uv.lock, optional wearable dependency Bleak3.0.2; C++17 native compiler. Current
host software supports Python3.11–3.14; target compiler remains actual Seeed nRF52
core1.1.12/Arduino CLI1.6.0, `Seeeduino:nrf52:xiaonRF52840Sense`.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest tests/test_phase15_wristband.py tests/test_phase9_wearable.py
uv run --frozen --all-extras python -m echotouch.wristband.cli --mode virtual
uv run --frozen --all-extras python -m echotouch.wristband.cli --mode virtual --self-test --motor 0
uv run --frozen --all-extras python -m phase15.verify --output results/local/wristband-v4-repeat
uv run --frozen --all-extras python -m phase15.build --cli PATH_TO_ARDUINO_CLI --config PATH_TO_ISOLATED_CONFIG --output results/local/wristband-build-repeat
```

Use new output directories. Existing Phase9 toolchain installation instructions apply;
no package/core update or upload is required if pinned tools are installed. Build runner
contains no upload command and no port selection. Five cases: USB dry-run, BLE dry-run
with ephemeral private compile PIN, HAL no-actuation, storage-API compile fixture,
expected refusal of unapproved physical build. None is an approved physical motor image.
The storage fixture could write the MCU journal if run: never flash it. No real PIN,
bond, compiled binary or hardware recording is published. Both firmware source hashes
before/after builds must match; an interrupted source-changing run is not credited.

`phase15.verify` reuses the native/PTY runner with v4 factories,20 warmup+200 measured
read-only GET_STATUS exchanges per path, no ENABLE/PLAY. It exports actual software RTT
CSV and source/lock snapshot; pseudoterminal byte I/O is not USB MCU timing. Build/native
CPU load and source versions differ across runs; do not infer an optimization win.

`echotouch.wristband.cli` uses the actual serial/Bleak adapter with v4 framing, one-in-
flight host and explicit identity. `--mode virtual` is default. Read-only status/watch
never enables output. `--self-test --motor N` simulates a bounded single-channel pulse.
All reports expose unknown battery/RSSI and explicit software-only scope. Command/ACK
logs support fault diagnosis, not an inferred physical packet-loss rate.

Deferred real commands, **after** approved hardware/profile/flash:

```sh
uv run --frozen --all-extras python -m echotouch.wristband.cli --mode serial --port EXACT_XIAO_PORT --device EXPECTED_ID --watch 2
uv run --frozen --all-extras python -m echotouch.wristband.cli --mode serial --port EXACT_XIAO_PORT --device EXPECTED_ID --self-test --motor 0 --electrical-approved
uv run --frozen --all-extras python -m echotouch.wristband.cli --mode ble --address EXACT_BONDED_PEER --device EXPECTED_ID --watch 2
```

The physical self-test additionally requires MCU physical-ready and exact interactive
`TEST MOTOR 0` confirmation. A CLI flag cannot override missing physical readiness or
MCU emergency/duty/lease gates. Do not run these against unidentified ports. BLE scan,
pairing and provisioning were not performed; support is exact Linux BlueZ with trusted
bond/MITM GATT, not any advertised device. Reconnect is explicit and disarmed; PLAY and
ENABLE never retry automatically. Legacy CLI/firmware keep their existing v3 semantics.

Host API: use `Client(link, echotouch.wristband.host.Host(expected_device=...))`, v4
SerialLink/BleLink and v4 Op/Packet. PLAY_PATTERN supports explicit masks for independent
channels; CANCEL_PATTERN value selects ID,0 cancels all. Keep source_ms fresh; heartbeat
cannot be fabricated from stale perception. This interface is for bench use only; it
is not wired into real hazard routing. Phase14's missing metric calibration still blocks
physical navigation. Full checks: locked pytest/Ruff/format, Phase4 historical regression,
Phase10 native faults/recorded replay and Phase0; unchanged real hardware gates remain open.
