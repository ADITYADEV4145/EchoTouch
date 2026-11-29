"""Bridge legacy acquisition metadata to explicit metrology abstention diagnostics."""

from datetime import UTC, datetime

import numpy as np

from echotouch.metrology.profile import Profile
from echotouch.rgbd.calibration import Calibration


class DepthGate:
    def __init__(self, config):
        self.profile = Profile.load(config.profile) if config.profile else None
        self.geometry = Calibration.load(config.geometry) if config.geometry else None

    def inspect(self, observation):
        sample = observation.depth if observation else None
        reasons = []
        result = {
            "depth_available": sample is not None,
            "profile_id": self.profile.profile_id if self.profile else None,
            "qualified_distance_m": None,
            "physical_calibration": False,
            "support_mask_available": False,
            "sync_qualified": False,
            "unit_declaration": None,
            "valid_fraction": None,
            "pairing_declaration": observation.pairing if observation else None,
        }
        if observation is None:
            result["scope"] = "synthetic/no raw sensor arrays; not camera metrology"
            result["reasons"] = ["no_raw_depth_contract"]
            return result
        if sample is None:
            reasons.append("depth_unavailable")
        else:
            # Reuse exact existing raw conversion/sentinel rules; no bbox-centre shortcut.
            z = sample.depth_m()
            result["unit_declaration"] = {
                "scale_m": sample.units_m,
                "scope": "adapter declaration, not independent units verification",
            }
            result["valid_fraction"] = float(np.isfinite(z).mean())
            if not np.isfinite(z).any():
                reasons.append("no_valid_depth")
            reasons.extend(
                ("unverified_legacy_source_clock_binding", "object_support_mask_unavailable")
            )
        if self.profile:
            reasons.extend(
                self.profile.check(
                    self.geometry, utc=datetime.now(UTC), mount_id=None, mount_delta_deg=None
                )
            )
        else:
            reasons.append("calibration_profile_missing")
        result["reasons"] = list(dict.fromkeys(reasons))
        return result
