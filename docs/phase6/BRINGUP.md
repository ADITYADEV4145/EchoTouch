# Astra RGB bring-up and reproduction

Use the existing EchoTouch checkout and locked environment. These commands run on
Linux with the Astra connected to the processing board. They do not enable motors.
The Phase 6 validation used an isolated source snapshot on the user's connected
VENTUNO Q; the original board checkout was left untouched.

```sh
uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest -q
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
```

The required RGB identity is USB `2bc5:0501`, video index 0. Depth USB `2bc5:0403`
is a different interface and is not opened by this profile. The exact stable path
is `/dev/v4l/by-id/usb-Astra_Pro_HD_Camera_Astra_Pro_HD_Camera-video-index0`.
No fallback to camera 0 or another camera is permitted. Check permissions and
identity before changing configuration; a missing path is recoverable, an incorrect
identity is fatal. On macOS use the existing native helper workflow; Linux UVC
identity validation deliberately does not pass there.

```sh
uv run --frozen --all-extras python -m echotouch.camera --probe \
  --camera-config configs/phase6/astra_rgb.json
uv run --frozen --all-extras python -m echotouch.camera --diagnose \
  --camera-config configs/phase6/astra_rgb.json --duration 180 \
  --output results/local/astra-diagnostic-001
ECHOTOUCH_TEST_CAMERA=1 uv run --frozen --all-extras python -m pytest -q \
  tests/test_phase6_hardware.py
```

Diagnostic runs save JSONL and a summary, without images. Use a new output directory
for each run. `--duration` includes acquisition startup. Requested 30 FPS and the
backend's nominal 30 FPS are separate from measured delivery FPS. Measurements use
host monotonic receive timestamps, not exposure timestamps. Device-level dropped
or duplicated frames and exposure latency remain unknown.

For the shared dashboard with RGB boxes and virtual output:

```sh
uv run --frozen --all-extras python -m echotouch.camera --preview \
  --camera-config configs/phase6/astra_rgb.json --duration 60 \
  --output results/local/astra-preview-001
uv run --frozen --all-extras python -m echotouch.run --mode live-virtual \
  --camera-config configs/phase6/astra_rgb.json --duration 20 --no-dashboard \
  --output results/local/astra-inference-001
```

The latter uses the existing hash-verified YOLOX Nano model at
`data/phase3/yolox_nano.onnx`; obtain it using the existing Phase 3 model procedure.
No accelerator, model or depth substitute is selected automatically. Preview alone
checks acquisition/display without detector inference. Loopback dashboard defaults
to port 8765; `--no-dashboard` suppresses HTTP and image encoding.

Recording is explicit and may contain identifiable surroundings. Obtain permission
and frame a controlled scene. Keep recordings private and outside Git.

```sh
uv run --frozen --all-extras python -m echotouch.camera --record \
  --camera-config configs/phase6/astra_rgb.json --duration 10 \
  --record-max-frames 45 --record-max-bytes 67108864 \
  --output results/local/astra-record-001
uv run --frozen --all-extras python -m echotouch.run --mode offline-virtual \
  --observation-recording results/local/astra-record-001/recording \
  --duration 60 --no-dashboard --output results/local/astra-replay-001
```

Recording stores schema-1 NPZ frames plus manifest/index with original timestamps,
source IDs, epochs, cumulative application drops and SHA-256. Compression is
lossless (`--record-compression compressed` or `none`). Persistent byte accounting
includes manifest, NPZ and index bytes. A single pending frame is temporarily written
before size enforcement and removed if rejected; budget is not a filesystem quota.
Frame/byte limits stop recording, not acquisition. Existing recordings are never
automatically deleted. Replay preserves ordered inputs and metadata; wall-clock
inference timing is not deterministic. RGB-only recordings remain RGB-only.

Capture overrides: `--uvc-device`, `--width`, `--height`, `--fps`,
`--capture-backend v4l2|any`, `--open-timeout`, `--read-timeout`. Stream overrides:
`--queue-capacity` (1–16), `--max-age` (.01–1 s), `--reconnect-attempts` (0–10),
`--backoff` (.01–10 s), `--duration` (up to 3600 s), `--diagnostic-interval`
(.1–60 s). Explicit flags override JSON. `any` must be explicitly requested and
still uses strict device identity. Read-only property reporting cannot establish
hardware exposure rate or driver-buffer age.

## Physical recovery checklist

1. Start a bounded diagnostic run, confirm fresh STREAMING frames.
2. Unplug only the Astra; leave the board transport connected.
3. Observe path disappearance, DEGRADED/RECOVERING and availability false. The
   dashboard must clear stale images and distance-dependent output stays inhibited.
4. Reconnect within the bounded retry budget; require fresh valid RGB frames and a
   new epoch before availability is restored. No queued old frames are replayed.
5. Save diagnostics; check the owned capture process exits on shutdown. Separately
   test absence beyond the retry budget: UNAVAILABLE, no infinite reconnect loop.

Default recovery permits five reconnection attempts, exponential backoff from
0.5 s capped at 5 s, with 4 s open and 1 s read deadlines. The budget applies to
the entire stream lifetime, not each fault. Create a new stream for a new session.
Do not mistake injected worker failure for a physical USB cable test.

A diagnostic-only helper makes the cable test reviewable:

```sh
uv run --frozen --all-extras python scripts/verify_phase6_recovery.py \
  --duration 150 --output results/local/astra-recovery-001
```

Wait for its `READY` line before removing the camera. It requires observed device
path absence, unavailable status and ten fresh frames in a new epoch for PASS;
no observed removal yields NOT VERIFIED rather than a false success.

Analyze an image-free diagnostics file using:

```sh
uv run --frozen --all-extras python docs/phase6/analyze_diagnostics.py \
  results/local/astra-diagnostic-001/diagnostics.jsonl \
  --output results/local/astra-analysis-001
```

The plot uses diagnostic sample number because sample intervals can vary during
startup/recovery. The CSV retains application drop/failure counts and RSS. A finite
run with a bounded queue does not establish indefinite memory stability.
