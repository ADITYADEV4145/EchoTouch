# Phase 3 execution gates

User directive received 2026-11-03 supersedes automatic commit/push instructions:
**no commits or pushes are authorized**. Preserve existing evidence and Git history.
Retain VENTUNO Q, UNO Q's development role, OAK-D S2, four motors/DRV2605L, TCA9548A
and two buttons. Upper-cane mounting remains conceptual and unvalidated.

## Step 0 inspection

Starting at local `97ef7f9`: four fixes and post-detection depth/tracking exist;
178 tests previously passed. Actual pretrained inference, standard real-recording
ingestion, scene representation and integrated simulator are missing. Resolve these
software prerequisites before marking Phase 3A complete. Moving-cane motion is
explicitly unknown/inhibited, not compensated. No real hazard labels are available.

## Acceptance defined before implementation

1. Execute a SHA-pinned pretrained detector on real RGB frames, with documented
   preprocessing/decoding/labels and CPU-only provenance. Unit-test malformed tensors,
   coordinates, NMS and loading errors; do not substitute fake detections for this run.
2. Read registered real RGB-D frames with units, intrinsics, timestamp association,
   license, recording/file hashes and no train/test frame mixing. Synthetic loader
   tests are separate from real smoke evidence. No recording enters Git.
3. Typed scene state contains current camera-relative objects/uncertainty, bounded
   local history, spatial depth evidence and unknown regions. Camera motion inhibits
   world-coordinate accumulation and directional guidance. Depth-only surfaces must
   not be called ground, walkable or safe.
4. Predictive events require reliable motion; observed proximity/appearance,
   persistent obstruction, rapid apparent range changes, uncertainty and source
   failures are separately labeled. Camera-relative change is not object velocity.
5. Replay actual detector/scene snapshots to A/B/C on identical events, log decisions
   and selected/suppressed cues, and show four virtual motors in an offline dashboard.
   Output includes unavailable guidance when geometry/health is insufficient.
6. Test a small priority/interruption haptic vocabulary and bounded explicit user
   preferences. No online learning or model D without independent relevant labels.
7. Store every new run in a new versioned directory. Report real smoke processing
   separately from synthetic label metrics and physical tests. Unlabeled recordings
   cannot yield hazard precision/recall. Match budgets with common transport limits
   and report health costs rather than claim fewer cues establish better safety.
8. Run complete tests, lint/format, replay, immutable-artifact checks and historical
   manuscript verification. Update methods/claims/limitations to actual behavior.

No physical integration, regulatory compliance or mobility effectiveness follows
from software acceptance. Any incomplete gate remains explicitly open in the final
implementation report; data/model/accelerator limitations are not hidden by mocks.
