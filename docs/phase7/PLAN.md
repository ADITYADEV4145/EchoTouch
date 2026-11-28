# Phase 7 acceptance plan

Start from7c6a9fe, clean worktree; rerun295-test baseline. Preserve metric tracking,
scene memory, scheduling and all Phase6 camera behavior. No physical guidance.

1. Extend YOLOX adapter provider/contracts; isolated persistent inference worker,
   explicit initialization/fallback/error status. Test checksum/tensor/provider faults,
   deadline/cleanup, fake and recorded-output replay. No silent NPU claim.
2. Add versioned RGB perception observation using existing Tracker + BoxObservation
   with absent position. Keep image-only tracks out of metric scene/schedulers.
   Test identity, ambiguity, occlusion, temporal confirmation, expiry and bounds.
3. Separate monocular image-motion analysis; background flow quality and relative
   track motion, never metric velocity/TTC. Test translation/low texture/fast pan.
4. Integrate into existing LivePipeline/run/dashboard, optional/headless. Inference
   failure must degrade perception while capture continues. Test no physical output,
   source reset, blank/dark/glare/blur, slow/failing model and sensor faults.
5. Measure actual board providers and CPU detector baseline; compare supported
   thread configurations on identical private frames. Other model/quantized variants
   require acquired compatible weights/license and are NOT TESTED if unavailable.
6. Real RGB smoke,45-frame actual recording tracking/replay, sustained run with
   latency/CPU/RSS/thermal telemetry; preserve adverse outcomes and no accuracy claim.
7. Locked pytest/Ruff + Phase0/1170 historical replay; evidence/report, commit/push
   using configured user identity, no AI contributor or co-author.
