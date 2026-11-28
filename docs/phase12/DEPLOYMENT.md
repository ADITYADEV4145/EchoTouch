# VENTUNO Q diagnostic deployment — template, not installed

Target the actual operator-identified VENTUNO Q Linux host. Do not substitute an UNO Q
or infer the exact product from an aarch64/Qualcomm device-tree string. Prior Phase6
receipts record Ubuntu24.04/aarch64/qcom kernel; that historical environment is not
fresh compatibility evidence for every firmware/OS version. Current ADB discovery
found zero targets, so new device/service/HIL results remain NOT TESTED.

## Prepare an offline release

On a trusted connected staging host, check out the release commit and install
uv0.10.2 as already pinned by CI. Use the existing uv.lock and all-extras environment.
A cache/wheelhouse must match target Linux/aarch64/Python; a macOS cache is not an ARM
Linux package bundle. Model weights are separate private assets: obtain through
existing Phase7 provenance/licensing workflow, verify the configured SHA256, never
commit them or fetch an unverified substitute at startup. Copy the trusted checkout,
correct target package cache and model to the board. Keep private camera recordings
outside the release tree. Run as a dedicated unprivileged user with verified video
permissions; no broad chmod777, root runtime or automatic pairing.

```sh
# At /opt/echotouch on the actual Linux/aarch64 target after offline assets are staged:
UV_OFFLINE=1 UV_CACHE_DIR=/private/operator/cache uv sync --frozen --all-extras
.venv/bin/python -m phase12.deploy preflight \
  --config configs/phase12/live_rgb_diagnostic.json \
  --output /private/operator/new-preflight-run
# Review JSON: architecture is not exact product identity; no stream is opened here.
.venv/bin/python -m phase12.deploy launch \
  --config configs/phase12/live_rgb_diagnostic.json \
  --output /private/operator/new-headless-run
```

Replace example private paths with owned existing parent directories. Never run these
examples verbatim as root. The preflight checks exact Astra RGB2bc5:0501 stable by-id/
sysfs identity and R/W access, model checksum, requested provider, config/references and
Linux ARM architecture. It never claims depth2bc5:0403 is a webcam, starts depth, flashes,
pairs BLE or supplies motor commands. A failed preflight exits2 with structured status;
`launch --dry-run` writes the argv even on an unready host without acquisition.
Diagnostics are headless, transport=none and no --activate. Alternate modes, real
transports, faults and dashboard activation are rejected by this launcher.

The current config is deliberately bounded300s/9000 frames, not an always-on daemon.
A successful bounded run exits; automatic continuation is not implied. Startup
smoke must show genuine RGB frames/model execution and unavailable metric guidance;
check per-run summary success/errors, source/model hashes, dropped frames, loop state
and complete trace. A checksum PASS is not model accuracy or accelerator support.
SIGTERM requests existing orderly shutdown. Inspect cleanup and trace completion;
SIGKILL/power loss cannot guarantee a finalized summary or filesystem durability.
Each launch uses a unique private output directory and umask0077; runtime leaf0700.
No cloud call is needed for inference once environment/model are staged. Optional
ONNX runtime telemetry diagnostics are not a dependency for results; service restricts
network address families to local UNIX sockets.

## Optional systemd template (operator action required)

`deployment/phase12/echotouch-diagnostic.service` and phase12.service_entry are supplied
for review only. No install, enable, start, user/group creation or device-permission
change was performed. Dedicated echotouch user/group, supplementary video group,
root-owned/read-only /opt/echotouch release, private StateDirectory, no capabilities,
NoNewPrivileges, strict filesystem policy, control-group shutdown and3 starts/300s
are explicit. char-video4linux device access permits video nodes; software still
checks exact Astra identity. Model/provider and hardware permission checks run before
acquisition. Preliminary TasksMax64/MemoryMax2G require target validation, not a proven
resource envelope. Do not add PrivateDevices=true without exposing the real camera.

Operator validation on the real host, before authorizing installation/enabling:

```sh
systemd-analyze verify deployment/phase12/echotouch-diagnostic.service
systemd-analyze security /private/path/to/reviewed-unit
```

Resolve warnings against the target's systemd version, Python path, service user,
video permissions and filesystem layout. Review actual journal retention; journald
can store identities/errors even with private application directories. Test failed
startup, repeated failures/rate limit, normal bounded exit, SIGTERM cleanup, offline
model availability and stale-state-free manual restart. Failures need investigation;
restart limits are not permission to loop physical guidance. No service test passes
on this Mac; systemd-analyze is unavailable here.

References checked from official docs with TinyFish:
[systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html),
[systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html),
[systemd.unit](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html).
They support template semantics, not tested hardware permissions or deployment success.
