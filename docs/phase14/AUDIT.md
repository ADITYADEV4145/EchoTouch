# Calibration audit

| Layer | Established software behavior | Remaining physical assumption |
|---|---|---|
| Phase5/Astra | Separate UVC RGB and isolated legacy OpenNI depth path; bounded initialization | Actual0403 device_open still fails. Webcam RGB is not depth. No DepthAI substitution. |
| Phase11 depth | Encoding/scale declared, owned buffer/stride/sentinels/mask checked, monotonic validator | SDK units and valid ranges need independent target measurement. No live qualification switch. |
| Phase11 pairing | Bounded four-frame queues, one-use nearest pairs, named clock mapping/expiry, stale/disorder handling | Host arrival is not exposure. Nominal30FPS proves no synchronization. |
| Phase11 geometry | Distorted intrinsics, depth→RGB R,t, z-buffer projection, date/source/resolution/mount gates | No current Astra K/distortion/extrinsics; publisher TUM defaults are diagnostic. |
| Phase11 association | Central ROI robust median/MAD, mixtures/occlusion rejected | Bounding-box center ray is not object center or whole-object nearest range. MAD is no calibrated probability. |
| Phase11 temporal/tracking | Conservative gap/jump behavior; motion/TTC only verified stationary/same-ray domains | Moving cane cannot identify ego-motion/object velocity from these observations. |
| Phase4 experiments | Risk-score calibration/reliability on synthetic templates | This is not camera calibration, distance truth or physical confidence. |
| Real replay | 30 TUM pairs, approximate timing, zero qualified metric hazards | One development recording is not30 independent experiments or Astra calibration. |
| New metrology | Content-bound companions, explicit surface support, candidate fits, session reports, latched faults | Physical acceptance requires real independently surveyed references and review. |

Existing validated interfaces and production runtime defaults remain unchanged. New
`echotouch.metrology` is an additive candidate subsystem. Upstream Phase11 contracts,
Synchronizer, Calibration/Intrinsics and fit tools are reused. Raw RGB-only inference
cannot fill missing metric distance. All live/recorded metrology profiles still abstain.

Actual USB trace is in Phase13, not inferred from a similar camera/processor. Serial,
current firmware, successfully negotiated depth modes, depth units, optical alignment,
mount pose and exposure clocks remain unmeasured. Pending profile contains nulls.
