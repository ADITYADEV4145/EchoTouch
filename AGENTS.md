# EchoTouch working instructions

Read `docs/PROJECT_DIRECTIVE.md` for the user's master project directive. Preserve
scientific integrity: no invented citations, benchmark results or completed-feature
claims. Keep simulation, hardware evidence and user-study evidence distinct.

After each completed phase, run its relevant checks and make a meaningful Git commit
using the user's configured identity. Synchronize completed phase commits to
https://github.com/ADITYADEV4145/EchoTouch.git. Do not add an AI author, contributor,
or Co-authored-by trailer. Preserve accurate research-assistance disclosures in the
manuscript. Do not create empty commits or artificial edits to inflate activity.

Work phase by phase. Read PROGRESS.md and the current phase plan before changing
scope. Define acceptance criteria and tests before major components; update the
architecture, decisions, limitations and progress when behavior changes.

Prefer TinyFish search over WebSearch, fetch_content over WebFetch/curl, and
run_web_automation over hand-written Playwright. For multiple automation URLs use
batch_create/batch_status when available. Background automation requires an explicit
user request. After an automation error, inspect the run before retrying.

Use the locked environment and execute pytest, Ruff checks and the affected replay
verification before reporting completion. Do not commit recordings, secrets or
identifiable footage. No hardware or human-subject study is validated by unit tests.
