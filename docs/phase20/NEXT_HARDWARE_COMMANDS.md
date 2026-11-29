# Exact next feasible hardware check

The next feasible test is **read-only identity and RGB regression**, not another attempt
with the unchanged failing depth SDK. No target is currently connected to this Mac.
Leave haptic circuits unpowered. Do not use another camera as a substitute. Logs may
contain identifiers; keep the directory private and review/redact before sharing.

On the Mac, the existing official ADB executable is:

```sh
/Users/adityapunjani/Library/Arduino15/packages/arduino/tools/adb/32.0.0/adb devices -l
```

Only after exactly the intended board is shown, use its existing terminal/ADB shell.
Run these commands **on that Linux board**, from a reviewed EchoTouch checkout containing
Phase20. Do not overwrite the historical checkout or assume current main was deployed.
`git rev-parse` must identify the reviewed audit revision. Confirm tools/private model
assets before proceeding; missing files are a stop condition, not a reason to fabricate
or download a substitute. No command below installs/enables a service or energizes motors.

```sh
pwd
git status --short
git rev-parse HEAD
uname -a
cat /etc/os-release
lsusb
ls -l /dev/v4l/by-id
export UV_CACHE_DIR=.uv-cache
export UV_PYTHON=3.12
lab_audit_dir="$(mktemp -d /tmp/echotouch-readonly.XXXXXX)"
chmod 700 "$lab_audit_dir"
uv run --frozen --all-extras python -m phase13.probe inventory --output "$lab_audit_dir/inventory.json"
uv run --frozen --all-extras python -m echotouch.camera --probe --camera-config configs/phase6/astra_rgb.json
uv run --frozen --all-extras python -m echotouch.camera --diagnose --camera-config configs/phase6/astra_rgb.json --duration 60 --output "$lab_audit_dir/rgb"
uv run --frozen --all-extras python -m phase20.service --require-linux --output "$lab_audit_dir/service-structure.json"
```

Verify actual depth USB2bc5:0403 and RGB2bc5:0501 and the configured stable video-index0
path. This probe/60s run tests RGB only; it cannot establish genuine depth, alignment,
range accuracy or physical vibration. A missing by-id node, wrong identity, permission
failure or incomplete duration stays a failed/unavailable diagnostic. Preserve outputs.
The service structure check substitutes a host Python executable for syntax validation;
it does not validate the real systemd service's deployment rights or device access.

For actual **depth**, the required next action is the prepared Phase13 vendor/driver
question set, plus new causal compatibility evidence. After a supported changed SDK/
firmware/OS pairing has been reviewed and a private hash-pinned config prepared, the
existing noncapture planner is:

```sh
uv run --frozen --all-extras python -m phase13.probe plan --config /ABSOLUTE/REVIEWED/NEW_CONFIG.json --output "$lab_audit_dir/depth-plan.json"
```

The config path is deliberately a placeholder: no supported new pairing/config exists
in this audit, so there is **no truthful ready-to-run depth capture command today**.
Do not reuse the old privileged40s operator command, erase the attempt ledger, change
USB permissions globally, flash firmware or assert missing OUT01 caused the timeout.
A planner PASS still does not authorize/validate physical depth; follow the bounded
changed-profile trial protocol and retain failed stages. See Phase13 report and
[VENDOR_SUPPORT.md](../phase13/VENDOR_SUPPORT.md).

Actual service validation later requires reviewed absolute user/venv/checkout/output
paths, device-group/SDK rights under its sandbox, independent SIGTERM/cleanup/restart
measurements and default-off checks. Actual motor tests start with unpowered inventory,
circuit/cutoff review and Phase15/19 bench cards, not a blind self-test command.
