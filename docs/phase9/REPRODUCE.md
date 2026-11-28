# Reproduce Phase 9 without wearable hardware

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.wearable.cli --mode virtual
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.wearable.cli --mode virtual --watch 2
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.wearable.cli --mode virtual --self-test --motor 0
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase9.verify --output results/local/phase9-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/verify_phase0.py --output results/local/phase9-phase0-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.regression --output results/local/phase9-historical-repeat
```

Native commands need a C++17 compiler and the source checkout; they compile the
same controller used by the MCU project with injected virtual drive functions.
No real serial port, radio or GPIO is opened by these commands. verify.py measures
native and POSIX pseudoterminal RTT, not USB hardware. Output paths must be new;
source archive, lock, CSV and summary accompany each run. Compiled .so stays local.

## Target cross-compilation, no upload

Use official Arduino CLI1.6.0 and the [Seeed package index](https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json).
Install `Seeeduino:nrf52@1.1.12` in an isolated data/download/user directory, then:

```sh
arduino-cli --config-file PATH_TO_ISOLATED_CONFIG core update-index
arduino-cli --config-file PATH_TO_ISOLATED_CONFIG core install Seeeduino:nrf52@1.1.12
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase9.build \
  --cli PATH_TO_ARDUINO_CLI --config PATH_TO_ISOLATED_CONFIG \
  --output results/local/phase9-build-repeat
```

The build runner supplies the existing .venv Python on PATH because the board
package calls `python`; the first attempt without that failed and is retained in
report evidence. It pins exact FQBN/core/C++17 and compiles USB dry-run, BLE dry-run,
and a hardware-HAL no-actuation fixture. A fourth build must fail without an approved
physical profile. The runner contains **no upload command**. CLI/core packages are
not vendored. Default config compiles radio/motor actuation out. The HAL fixture
unconditionally prevents actuation and advertises not-ready; its zero profile is
not usable hardware calibration. An ephemeral BLE PIN is generated solely for
compile validation, logs are redacted, and no board is provisioned.

## Deferred real transport commands

After hardware qualification and explicit authorization, the same CLI supports
`--mode serial --port EXACT_PORT --device EXPECTED_ID` (POSIX USB CDC) and
`--mode ble --address EXACT_BONDED_PEER --device EXPECTED_ID` (qualified Linux BlueZ).
Read-only `--watch 2` polls status and acknowledges button events; it never enables.
`--mode scan` lists BLE advertisements without connecting. These modes were **not**
run against wearable hardware during this phase. Pairing/trust is a separate,
supervised OS provisioning step; consult BLE_SECURITY.md. Do not publish private
peer identities/bonds or treat macOS pairing success as equivalent BlueZ evidence.

Physical self-test additionally requires `--self-test --motor N --electrical-approved`
and exact interactive confirmation after physical-ready capability. This is a bench
operation, never a CI action. Do not upload a physical-enabled image from these
instructions without the approved circuit/profile and explicit operator authorization.
No automatic adapter connects Phase8 hazards to physical output.
