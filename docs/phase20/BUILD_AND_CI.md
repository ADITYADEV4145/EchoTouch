# Build, CI and deployment audit

Official action references were resolved through GitHub's tag API and release pages:
[checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1)
`3d3c42e5aac5ba805825da76410c181273ba90b1` and
[setup-uv v10.3.0](https://github.com/astral-sh/setup-uv/releases/tag/v10.3.0)
`1c37ad07a6a961277cf70c0d37d6f313000f5884`. Action manifests use Node24. This updates
workflow infrastructure while retaining the measured uv executable0.10.2 and uv.lock.
Versions were checked during this audit, not inferred from similar actions.

Both workflows now use immutable action SHAs, Ubuntu24.04 runner family, contents:read,
no persisted checkout credentials,30-minute job timeout and cancellation of superseded
runs. Hosted runner images/OS packages still evolve; this is not a bitwise VM lock.
Main Python3.11–3.14 matrix retains explicit interpreter validation. Deployment now
explicitly sets UV_PYTHON3.12, preventing project interpreter preference from silently
selecting another environment, and triggers for firmware/runtime/config/tests/lock
changes. Deployment adds bounded native ASan/UBSan and diagnostic service structure
checks. Full histories remain available for historical measured-source verification.

Locked installation uses `uv sync --frozen --all-extras`, `uv lock --check --offline`
and `uv pip check`. The dependency lock has hashes; Hatchling1.27.0 is pinned.
Native build requires C++17 and records compiler path/platform; Apple clang17 host
and Seeed core1.1.12/CLI1.6.0 cross-compiler are separate toolchains. No silent target
upgrade or Qualcomm acceleration claim. Existing target Python3.12.3 packages were
historically distinct from local3.12.9; a new exact target environment remains M3.
No new vulnerability scan or clean-machine air-gapped install is claimed.

## Sanitizer scope

`phase20.sanitizers` compiles v3 and v4 host malformed-packet/lifecycle harnesses with
ASan+UBSan and runs an intentionally invalid heap write. Success requires the negative
control's actual heap-buffer-overflow diagnostic, not merely a nonzero exit code.
Each compile has60s and execution30s limits; failures/timeouts produce structured
JSON and logs. Legacy core is included through the v3/v4 code. Coverage is bounded:
100boots/10000 unauthorized malformed packets per positive harness, not exhaustive
valid-pattern coverage. Existing valid-pattern behavior is unit/native-tested separately.

All three macOS instrumented binaries timed out both sandboxed and unrestricted,
including the deliberately failing control. Thus local **ASan INCOMPLETE**, neither
memory-safety PASS nor a diagnosed application fault. Historical UBSan-only PASS remains
separate. Linux CI on dc065d2 passed both host harnesses and detected the deliberate heap overflow;
see evidence/sanitizers-linux.json. This closes the scoped host sanitizer gate, not
macOS runtime completion, exhaustive valid-path coverage or proprietary SDK/MCU HAL checks.
Proprietary SDK libraries cannot be retroactively sanitized; Astra bridge/probe has
fixture/syntax/build historical evidence and remains unqualified for actual acquisition.
Bare-metal MCU target instrumentation/physical driver races are outside host ASan.

## Service scope

`phase20.service` checks the exact existing diagnostic unit contract and loads its
transport-none, unactivated RGB config through the existing validator. Linux
systemd-analyze, when available, validates a temporary unit with only ExecStart replaced
by the current Python executable. This permits honest structural checking on CI without
pretending the target's absolute executable exists. User/working directory/output path,
sandbox directives and all other template fields remain unchanged. macOS lacks this
analyzer; local Linux syntax check is UNAVAILABLE. Hosted Linux structural verification passed
with analyzer exit0 (evidence/service-linux.json). The template is not installed or
started. Actual target execution/permissions/library paths/shutdown remain D2.

## Resource endurance scope

`phase20.endurance` runs the existing synthetic/native Coordinator with activation false
for >=300 actual wall seconds, repeating full lifecycles with5s pauses. It records own
current RSS from ps, FDs, per-session success and full private session receipts. After
three warmup sessions it screens growth against32MiB, max512MiB and8FDs. Missing RSS,
short duration or failed sessions cannot pass. This is a lifecycle resource regression
screen, not a continuous paced acquisition/inference test, worker-wide/system memory
measurement, power/thermal/endurance qualification or proof of absence of leaks. Other
checks ran concurrently; timings are not an isolated performance comparison.

## Reproduction (new output paths required)

```sh
export UV_CACHE_DIR=.uv-cache
export UV_PYTHON=3.12
uv sync --frozen --all-extras
uv lock --check --offline
uv pip check
uv run --frozen --all-extras python -m pytest -q
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
uv run --frozen --all-extras python -m phase20.audit --output results/local/audit-repeat
uv run --frozen --all-extras python -m phase20.sanitizers --output results/local/asan-repeat
uv run --frozen --all-extras python -m phase20.service --output results/local/service-repeat.json
uv run --frozen --all-extras python -m phase20.endurance --duration 300 --output results/local/endurance-repeat
uv run --frozen --all-extras python -m phase15.build --cli deployment/local/phase9-tools/arduino-cli --config deployment/local/phase9-tools/arduino-cli.yaml --output results/local/firmware-repeat
```

The final build needs the existing private installed pinned core/config; a clean checkout
alone does not contain it. Never flash a compile fixture. Models/real smoke recording
are private hashed assets; recorded replays require existing lawful copies. Full source
snapshot now includes phase20 helpers/tests/harness, preserving all older sources.
