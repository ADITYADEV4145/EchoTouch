# Data management and withdrawal plan — DRAFT / NO HUMAN DATA

Owner/institution/PI/data custodian/storage service/access roles/retention periods/
withdrawal data-lock date are TBD and require responsible-office approval. No human
responses, identifiers, signed consent, audio/video or health records were generated.
No tool collects them. Do not use public GitHub, an open dashboard or this release
bundle for participant data.

Separate categories: source/model inference; independently measured instrument truth;
human annotation/response; synthetic labels; identifiable consent/contact records.
Never promote model outputs to truth. Use random study codes for trial records and
store the identity key/consent separately under restricted institutional access. Limit
collection to needed tasks/access accommodations; avoid exact birthdates, addresses,
medical diagnoses and incidental bystander footage unless specifically justified.
Disability/access preferences can themselves be identifying or sensitive.

Proposed coded record fields (NOT actual records): approved protocol/material version,
study/session/condition/trial codes, randomized order seed, actual stimulus identity,
verified physical onset/off references and clock domain, response category/unknown/
nonresponse, response timestamp/boundary, training versus scored flag, accommodations,
technical failures/exclusions, stop/withdrawal, optional subjective rating/text, and
redacted instrument/source hashes. No name, contact, diagnosis or fabricated value.
Keep intended command, ACK and externally observed vibration separate. Technical
failure is not a successful response or evidence of participant inability.

Approved institution must define encryption/storage/backups, named role-based access,
access revocation/audit, transfer method, local-device handling, lost-device/breach
response and retention/deletion schedule before collection. Public logs contain no
faces, raw recordings, addresses, BLE peers, private passkeys or participant identifiers.
Hashing an identifying file is provenance, not guaranteed anonymization. Assess
re-identification in free text/voice/scene/metadata; aggregate sharing needs scope review.

Obtain separate choices for optional recordings/sharing and specify refusal alternatives.
On withdrawal stop task and future collection immediately; explain what identifiable
unused data can be removed and by what date, what must be retained by applicable policy,
and why already anonymized/aggregated material may not be recoverable. Do not promise
unlimited deletion or mandatory retention without an institutional decision. Store
withdrawal requests separately and limit access. Publish no raw human data by default.

Software/synthetic reproducibility remains public only within owner-selected rights:
code/config/lock hashes, synthetic inputs/labels/traces, methods/analysis and negative
results. Private licensed real camera data/model/SDK binaries stay excluded. Synthetic
fixtures and empty templates are not an ethics-approved participant dataset.
