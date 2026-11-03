# EchoTouch deployment track

This directory contains **isolated software prototypes and bench protocols**.
It does not import or replace `echotouch.research`, install DepthAI/QNN/BLE packages,
or claim connected hardware. Start with:

- [Compatibility matrix](../docs/deployment/COMPATIBILITY_MATRIX.md) and
  [integration gates](../docs/deployment/INTEGRATION_PLAN.md).
- [Compute allocation](../docs/deployment/ARCHITECTURE.md) and
  [model optimization experiment](../docs/deployment/MODEL_OPTIMIZATION.md).
- [Mechanical/power concept and fit gates](../docs/deployment/MECHANICAL_POWER.md).
- [Electrical topology, GATT/wire specification and failure handling](../docs/deployment/BLE_WRISTBAND.md).

From the repository root, use the existing locked environment without adding dependencies:

```sh
uv run --frozen --all-extras python -m pytest -q tests deployment/tests
uv run --frozen --all-extras python -m deployment.demo
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
```

Invoke pytest through `python -m` so this separate prototype package resolves from
the repository root; it is deliberately outside the installed research package and
the existing default test-path setting. Existing research-only commands still work.
`deployment/results/mock_trace.json` is a deterministic **virtual** protocol trace,
not BLE delivery, electrical or vibration timing. Real discovery, authentication,
clock synchronization, status codec, firmware/driver calibration and actuator IO
are not implemented by this mock. Reconnect backoff and ACK retry are logical models.

Keep device-specific captures, CAD vendor assets, bond keys, identifiers and recordings
under ignored `deployment/local/`. Sanitize logs before deliberate publication.
`research/sources.json` records primary-source access and unresolved conflicts.
The official Arduino datasheet's ≥20 cm body-separation requirement blocks a
validated chest enclosure; bench planning does not override it.

To reproduce the manufacturer-file envelope calculation after downloading the linked
STL/STEP into the ignored folder:

```sh
uv run --frozen --all-extras python -m deployment.inspect_cad --stl deployment/local/cad/DM9098S2_enclosure.STL --step deployment/local/cad/DM9098S2_enclosure.stp --output deployment/local/cad-envelope.json
```

This checks vertices and associated STEP units, not assembly collision or real fit.
The OpenSCAD concept needs a measured full board/fan height and has not been rendered
or checked in a CAD kernel. The documented concept depth allowance includes a future
lid; the source models an open tray/envelopes only.

## Hardware verification materials

[Verification procedures](../docs/deployment/VERIFICATION.md), `bench_suite.json` and
`results/hardware_not_run.json` distinguish all 11 unperformed physical categories
from the simulated transport trace. Create a new local run ledger with:

```sh
uv run --frozen --all-extras python -m deployment.bench init --ledger deployment/local/run/ledger.json
uv run --frozen --all-extras python -m deployment.bench validate --ledger deployment/local/run/ledger.json
```

`telemetry.py` summarizes separately labelled external latency/power/thermal CSV; it
does not acquire measurements or authenticate evidence. See [validation status](VALIDATION.md).
