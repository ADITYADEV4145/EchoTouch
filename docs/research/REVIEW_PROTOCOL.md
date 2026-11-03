# Structured rapid review protocol and audit trail

Date: 2026-11-02 (America/Chicago). This is a structured rapid scoping review, not
an exhaustive systematic review or a registered PRISMA study. One assistant performed
search/extraction; no independent second screening or inter-rater agreement is claimed.

## Questions and search scope

1. Which sensing, wearable, tactile-encoding and information-filtering components
   already exist in assistive mobility?
2. What evidence connects warning presentation to comprehension, response and overload?
3. What does uncertainty estimation/calibration justify, particularly under shift?
4. Is uncertainty-aware or personalized haptic feedback already established?
5. What evidence would distinguish a scheduling contribution from device integration?

Search covered assistive navigation wearables, camera-based assistance, RGB-D spatial
perception, sensory substitution, tactile design, alarms/overload, selective risk-aware
prediction, uncertainty, edge resource allocation, and adaptive/personalized feedback.
The date range was unrestricted to include foundational work; recent 2026 work was
screened rather than excluded because it challenged novelty. English accessible
primary text, publisher abstracts and institutional records were used. Query strings
and discovery URLs are in search_log.json. Search-engine ranking and retrieval
availability limit recall; no numeric database-wide search count is claimed.

## Eligibility and extraction

Include primary empirical/method/dataset papers relevant to the five questions.
Prioritize verified peer-reviewed records. Include one design review as secondary
background, and retain the directly relevant GuideTouch preprint with explicit status.
Exclude marketing claims, unverified papers, title-mismatched pages and unsupported
secondary summaries as evidence. Author-version text can support extraction when
publication metadata is separately verified. Crossref publisher deposits verify
authorship, venue and DOI; they do not substitute for reading methods/results.

Deduplicate by DOI or normalized title. Twenty-one unique papers are retained:
twenty have verified peer-reviewed publication records (one is a review); one is a
preprint whose archival publication status remains unverified. Full author lists,
bibliographic fields, research question, hardware, algorithm, dataset, participants,
metrics, findings, limitations and relevance are recorded in literature_register.json
and generated CSV/EVIDENCE_TABLE.md. Missing extraction is labeled not verified, not
interpreted as no participants, no algorithm or no evaluation.

Read coverage is a required field. Abstract/preview-only entries support bounded
claims, not detailed algorithm reproduction. Reviewer assessments are distinguished
from limitations expressly reported by authors. No third-party effect sizes are
pooled, reanalyzed or transferred to EchoTouch. Numerical paper results are generally
omitted where their task definitions could be confused with EchoTouch metrics.

## Retrieval and bibliographic checks

TinyFish search/fetch retrieved primary and institutional content. Batch creation
was not available; multi-URL fetch was used in groups of at most ten. Fetch failures
were not treated as negative scientific evidence. Examples:

- ACM direct pages were blocked for some records; publisher-deposited metadata and
  institutional/author-version sources were used with explicit coverage labels.
- An MDPI endpoint with article number 235 was title-mismatched and excluded; the
  verified Khusro paper is article 361, DOI 10.3390/s22010361.
- A failed guessed publisher metadata endpoint was excluded; Hazra's DOI was verified
  from its institutional record as 10.1109/ACCESS.2024.3451354.
- Meng's paper has a 2014 online date but a 2015 journal issue; this review cites 2015.
- Lin's CVF page has placeholder page metadata 0--0. These pages are omitted rather
  than copied into the bibliography; the verified proceedings link is retained.
- TUM's original 2012 paper states CC BY 3.0 while the current official site states
  CC BY 4.0 unless excepted. Archive-specific permission checks remain necessary.
- VPL's 2026 UMAP publication and DOI were verified in publisher-deposited metadata;
  it must not be presented merely as an unrelated unreviewed preprint.

## Remaining review work before archival submission

Expand searches beyond this rapid sample, obtain full text for abstract-only direct
comparators, complete forward/backward citation screening with documented exclusions,
and have a human researcher independently verify extraction. Read and reproduce the
closest actual filter/scheduling policies under compatible input/cue constraints.
Recheck publication corrections, venue policy and deadlines immediately before submission.
The current matrix cannot establish that no similar scheduler exists.
