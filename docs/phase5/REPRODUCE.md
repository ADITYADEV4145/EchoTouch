# Reproduce the software path

Run from repository root. Existing assets are private/ignored; obtain them using
Phase3's hash-verified asset workflow and comply with its dataset/model licenses.
Use unique output directories; failed runs must not be overwritten.

```sh
uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest -q
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
uv run --frozen --all-extras python -m phase5.http_smoke
uv run --frozen --all-extras python -m echotouch.run --mode offline-virtual \
  --manifest data/phase3/tum-fr1-xyz-smoke-v2/manifest.json \
  --output results/local/phase5-replay-new --duration 60 --port 8765
```

Open `http://127.0.0.1:8765` while a run is active. A short 30-frame replay ends
quickly and closes the server; the JSONL trace/CSV/summary persist. The dashboard
is a laboratory diagnostic and provides no route guarantee. Use `python -m pytest`
from the root: the direct pytest console script in this local environment omitted
root namespace packages and failed collection; that failed log is preserved.

## Camera

Probe without explicit streams reports capabilities only; it does not open another
camera or claim capture. No synthetic fallback exists.

```sh
uv run --all-extras python -m echotouch.camera --probe
swiftc deployment/phase5/astra_rgb.swift -o deployment/local/astra-rgb
uv run --all-extras python -m echotouch.camera --probe \
  --rgb-helper deployment/local/astra-rgb --duration 3
uv run --all-extras python -m echotouch.run --mode live-virtual \
  --rgb-helper deployment/local/astra-rgb --duration 60 \
  --output results/local/phase5-live-new --port 8765
```

macOS needs camera permission for the launching executable. The Swift helper uses
only exact `Astra Pro HD Camera`, leaves active format unchanged and copies BGRA
buffers to a bounded framed pipe. AVFoundation presentation time is not an independently
verified exposure timestamp. RGB-only mode runs 2D detection and explicitly reports
unknown spatial distances. It can be useful before depth is available.

On Linux choose an explicit Astra `/dev/v4l/by-id/...` RGB node; do not guess
`/dev/video0`. Build the depth bridge only against a vendor SDK matching that OS/ABI:

```sh
cmake -S deployment/phase5 -B deployment/local/astra-build
cmake --build deployment/local/astra-build
uv run --all-extras python -m echotouch.camera --probe \
  --openni-bridge deployment/local/astra-build/libechotouch_astra.so --require-depth
```

Set `OPENNI2_INCLUDE` to SDK Include and `OPENNI2_REDIST` to its library directory,
with vendor sensor plugins/runtime search paths per SDK instructions. This command
is a build recipe, not a verified ARM64 deployment result. It deliberately requests
640×480 depth at 30 Hz, supports 1 mm or 0.1 mm native depth units, and rejects
other products/modes. Metadata FOV is not promoted to verified camera intrinsics.

Add `--uvc-device /dev/v4l/by-id/ACTUAL_ASTRA_RGB_NODE` and the bridge to the run
command when available. `--require-depth` forbids depth-free startup. Fusion stays
off until `--calibration` names a schema1 file accepted by `Registration.load`:
rectified RGB/depth camera models, rigid R/t in meters, exact product binding,
nonempty external evidence and separate verified/timing_verified flags. Never set
those flags from predictions or a same-size image assertion. The calibration
schema is implemented, but physical values must be measured, not supplied here.

`python -m echotouch.camera --record --output NEW_DIR ...` records raw observations.
The dashboard record control or `echotouch.run --record` writes private captures
under the run directory. Replay with `--mode offline-virtual --observation-recording
RECORDING_DIR`; stored stream absence remains absence. Use ignored
`results/local/` for personal images. No recordings are uploaded by the tool.

## UNO Q virtual-only integration

Use official Android platform-tools ADB. Inspect `adb devices` and select the
actual device; no implicit serial port is used. All service files are temporary.

```sh
uv run --all-extras python -m phase5.bridge_bench --help
uv run --all-extras python -m phase5.bridge_bench --adb /ABS/PATH/adb \
  --device ACTUAL_SELECTOR --output results/local/uno-new --keep-service
```

Use the returned task-owned `remote_service` path with `echotouch.run` arguments
`--adb /ABS/PATH/adb --uno-device ACTUAL_SELECTOR --uno-service RETURNED_PATH`.
The service runs only during the client session. Without `--keep-service` the bench
script removes its temporary folder. After a kept-service run, remove only the
exact returned task-owned `/tmp/echotouch-phase5-...` folder using ADB.

The supported duplex invocation is `adb -s SELECTOR shell -T python3 -u SERVICE`.
An `exec-out` attempt timed out; its failed result remains preserved. USB connection
is to Linux on UNO Q, not a flashed MCU and not a BLE peripheral. Selecting
`--mode live-physical` fails before creating output. Do not bypass that gate.

Regenerate descriptive measured figures:
`uv run --all-extras python -m phase5.plot_measurements`.
The source runs remain fixed and are not substituted by future faster runs.
