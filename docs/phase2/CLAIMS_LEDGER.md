# Phase 2 claims and evidence ledger

| Claim | Status | Evidence/required next evidence |
|---|---|---|
| Four specified audit defects corrected | Verified software behavior | Phase 2A report and regressions; no physical guarantee |
| Historical study evidence preserved | Verified bytes and replay metrics | 4200 fresh runs; archived files unchanged |
| Registered box-depth geometry and bounded tracking implemented | Tested on synthetic fixtures | 20 geometry/tracking tests; provided boxes, not model detections |
| Adapter emits risk-engine-compatible observations | Tested on synthetic NPZ replay | All A/B/C accept snapshots; temporal suppression retained |
| Unverified camera motion cannot enable TTC through adapter | Tested on synthetic fixtures | Motion defaults unknown and risk context inhibits prediction |
| Pretrained model inference | Unimplemented in this increment | Acquire permitted pinned weights; implement and validate reference decode |
| Robust real-world depth and tracking | Unverified | Independent real recordings, reference distances and IDs |
| Walkable surface segmentation | Unimplemented/unverified | Ground-relevant model taxonomy and independent evaluation; no safe-route inference |
| Cane motion compensation | Unimplemented/unverified | Calibration, recorded motion/reference and observability assessment; no assumed IMU |
| Matched-budget adaptive improvement | Not tested | Versioned Phase 2E experiments; historical adverse results retained |
| Hardware, wireless and physical motor stop | Blocked by unavailable measurements | Real device test ledger remains 11 not_run |
| Cane-mounted assembly suitable for mobility | Unverified | Vendor separation, CAD, weight, mechanical, optical and thermal evidence |
| Benefit to blind/low-vision users | Unverified | Collaborative requirements, ethics determination, controlled evaluation |

No new board or hardware quantity is authorized. The original UNO Q keeps its
prototyping role; the wrist controller/interface remains a hardware decision gate.
