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
