# Phase12 remote CI follow-up

After pushing b2739d2, actual Actions inspection exposed an inherited Phase11 failure:
`test_measured_commit_hash_and_current_source_are_distinguished` could not access
historical measured commit0e42db3 in the research workflow's shallow checkout. Keep
the integrity test; fetch full history, as the separate deployment workflow already did.

The failure log also showed the job labeled Python3.13 executing Python3.12. The
repository .python-version=3.12 overrode later uv run calls despite an earlier sync
request for the matrix version. Set UV_PYTHON for the whole matrix job and assert the
actual interpreter's major/minor version before testing. Never claim a version matrix
from job names alone. See [official uv Actions guidance](https://docs.astral.sh/uv/guides/integration/github/).

This targeted workflow correction does not change runtime algorithms, model, lock,
recorded outcomes or source snapshot7f022622e9af75dcdc448427b9aa38fa2c524c5ed285bcc966e86315d72cc96f.
Public source/experiment manifests remain tied to their actual measured source.
The pre-fix failure is not deleted or marked PASS. Remote job status must be inspected
before claiming the corrected Python3.11–3.14 matrix has passed. Local452+4 tests and
a clean post-commit synthetic smoke remain separate evidence, not substitutes for CI.

Verified outcome on e840c24: all four real interpreter assertions passed, followed by
450 passed/6 explicit skips per job. Actual versions:3.11.14,3.12.12,3.13.12,3.14.3.
The extra two skips versus local452+4 are private licensed recording/model tests;
these assets were deliberately not committed. Lint, Phase0, upstream/analytic replay
and exact serialized Phase12 CI replay all pass. The separate deployment workflow
on b2739d2 passes too. Exact jobs/URLs and old failure are in evidence/remote-ci.json.
Node20 deprecation/forced Node24 action annotations remain a maintenance item, not
a failed job or proof that all future action versions are compatible.

The original release_v2 artifact index was generated at b2739d2 before this CI
follow-up. Its documentation hashes can be verified by checking out that commit.
Source/config/lock snapshots and numeric measurements remain unchanged. The added
CI receipt and revised116-row acceptance matrix extend that record without rewriting
measured outcomes or relabeling the historical failed workflow.
