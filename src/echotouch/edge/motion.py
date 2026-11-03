"""Experimental RGB-D camera-relative transform. Never establishes cane/body alignment."""

from dataclasses import dataclass

import numpy as np

from echotouch.vision.contracts import CameraModel


@dataclass(frozen=True)
class MotionEstimate:
    state: str
    epoch: int
    previous_to_current: np.ndarray | None
    inlier_fraction: float = 0.0
    reprojection_px: float | None = None
    confidence: float = 0.0  # geometric support heuristic, NOT calibrated probability


class RGBDMotion:
    def __init__(self, camera: CameraModel):
        self.camera = camera
        self.epoch = 0
        self.previous = None
        self.last_time = -1.0
        self.origin_to_current = np.eye(4)

    def failed(self, reason):
        self.epoch += 1
        self.origin_to_current = np.eye(4)
        return MotionEstimate(reason, self.epoch, None)

    @property
    def intrinsic(self):
        c = self.camera
        return np.array([[c.fx, 0, c.cx], [0, c.fy, c.cy], [0, 0, 1]], dtype=np.float64)

    def solve(self, xyz, uv, dt):
        import cv2

        xyz, uv = np.asarray(xyz, dtype=np.float64), np.asarray(uv, dtype=np.float64)
        if not 0 < dt <= 0.25:
            return self.failed("timestamp_gap")
        if (
            xyz.ndim != 2
            or xyz.shape[1:] != (3,)
            or uv.shape != (len(xyz), 2)
            or len(xyz) < 20
            or not np.isfinite(xyz).all()
            or not np.isfinite(uv).all()
            or (xyz[:, 2] <= 0).any()
        ):
            return self.failed("insufficient_valid_correspondences")
        coverage = np.ptp(uv, axis=0) / [self.camera.width, self.camera.height]
        if min(coverage) < 0.25:
            return self.failed("poor_image_coverage")
        ok, r, t, inliers = cv2.solvePnPRansac(
            xyz,
            uv,
            self.intrinsic,
            None,
            iterationsCount=100,
            reprojectionError=2.0,
            confidence=0.999,
            flags=cv2.SOLVEPNP_EPNP,
        )
        if not ok or inliers is None or len(inliers) < 20 or len(inliers) / len(xyz) < 0.6:
            return self.failed("geometric_rejection")
        ids = inliers[:, 0]
        projected, _ = cv2.projectPoints(xyz[ids], r, t, self.intrinsic, None)
        error = float(np.median(np.linalg.norm(projected[:, 0] - uv[ids], axis=1)))
        if error > 1.5 or np.linalg.norm(t) / dt > 3 or np.linalg.norm(r) / dt > 5:
            return self.failed("implausible_or_noisy_transform")
        transform = np.eye(4)
        transform[:3, :3] = cv2.Rodrigues(r)[0]
        transform[:3, 3] = t[:, 0]
        self.origin_to_current = transform @ self.origin_to_current
        fraction = len(ids) / len(xyz)
        return MotionEstimate(
            "supported", self.epoch, transform, fraction, error, fraction * max(0, 1 - error / 2)
        )

    def update(self, rgb, depth_m, timestamp_s):
        import cv2

        c = self.camera
        if (
            rgb.shape != (c.height, c.width, 3)
            or depth_m.shape != (c.height, c.width)
            or not np.isfinite(timestamp_s)
            or timestamp_s <= self.last_time
        ):
            self.previous = None
            return self.failed("invalid_frame_or_timestamp")
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        keypoints, descriptors = cv2.ORB_create(nfeatures=800).detectAndCompute(gray, None)
        prior = self.previous
        self.previous = (keypoints, descriptors, depth_m.copy(), timestamp_s)
        self.last_time = timestamp_s
        if prior is None:
            return self.failed("initializing")
        keys, desc, depths, when = prior
        if desc is None or descriptors is None:
            return self.failed("texture_failure")
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(desc, descriptors, k=2)
        xyz, uv = [], []
        for pair in pairs:
            if len(pair) != 2 or pair[0].distance >= 0.7 * pair[1].distance:
                continue
            match = pair[0]
            x, y = keys[match.queryIdx].pt
            ix, iy = int(round(x)), int(round(y))
            if not (0 <= ix < c.width and 0 <= iy < c.height):
                continue
            z = float(depths[iy, ix])
            if not np.isfinite(z) or not 0.15 <= z <= 8:
                continue
            xyz.append(((x - c.cx) * z / c.fx, (y - c.cy) * z / c.fy, z))
            uv.append(keypoints[match.trainIdx].pt)
        return self.solve(xyz, uv, timestamp_s - when)


def compensated_velocity(previous_xyz, current_xyz, estimate, dt):
    """Residual object velocity in CURRENT camera axes; not body velocity or cane TTC."""
    if estimate.state != "supported" or estimate.previous_to_current is None or not 0 < dt <= 0.25:
        return None
    previous_xyz, current_xyz = np.asarray(previous_xyz), np.asarray(current_xyz)
    if (
        previous_xyz.shape != (3,)
        or current_xyz.shape != (3,)
        or not np.isfinite(previous_xyz).all()
        or not np.isfinite(current_xyz).all()
    ):
        return None
    expected = (estimate.previous_to_current @ np.r_[previous_xyz, 1])[:3]
    velocity = (current_xyz - expected) / dt
    return velocity if np.linalg.norm(velocity) <= 10 else None
