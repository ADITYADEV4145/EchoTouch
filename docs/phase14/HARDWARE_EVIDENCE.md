# Evidence matrix

| Gate | State | Evidence | Next acceptance action |
|---|---|---|---|
| Actual VENTUNO Q/Astra enumeration | VERIFIED | Phase13 target-trial.json,2bc5:0403/0501 | Bind private serial/USB identity during capture |
| Existing pinned ARM64 native build | VERIFIED | Phase13 native-build/private hashes | Verify supported replacement driver if supplied |
| Device::open on actual kernel1089 | FAIL | Privileged USB timeouts; cleanup completed | Vendor-supported causal driver investigation |
| Fresh RGB after failed depth trial | UNVERIFIED | Earlier working RGB retained; no fresh regression | Bounded UVC check after SDK cleanup |
| Current firmware/depth formats/scale | UNVERIFIED | No device API open; historical FW response is separate | Read metadata and independently verify units |
| Profile/transform/schema/error gates | TESTED ONLY IN SIMULATION | 29 new tests, analytic artifacts | Hardware profile and independently validated domain |
| RGB/depth intrinsic capture | BLOCKED | No actual target/image measurements | Survey target and capture split sessions |
| RGB-depth alignment/extrinsics | BLOCKED | No independent paired corner/surface dataset | Fit plus held-out independent alignment |
| Camera-to-cane pose | BLOCKED | No surveyed physical fixture/mount | Measure pose/height/axes/remount sensitivity |
| Exposure clock mapping/drift | BLOCKED | Analytic event controls only | External timing reference, held-out drift |
| Surface distance/error/repeatability | BLOCKED | Physical dataset0 rows; null metrics | Independent range/material/angle sessions |
| Moving-cane/occlusion sensitivity | BLOCKED | Failure gates analytic only | Controlled fixture plus external motion truth |
| Physical uncertainty envelope | BLOCKED | All real components unknown | Domain-specific bounded or empirical evidence |
| Hazard/haptic physical guidance | BLOCKED | Always false; live metric unavailable | Separate reviewed qualification and hardware/ethics gates |

No unit test satisfies a physical row. No alternative camera has been qualified or
substituted. Neither recorded TUM diagnostics nor exact geometric fixtures establish
Astra accuracy or a reliable moving-cane assistive system.
