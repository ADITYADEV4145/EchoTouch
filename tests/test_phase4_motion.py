import numpy as np
import pytest

from echotouch.edge.motion import RGBDMotion, compensated_velocity
from echotouch.vision.contracts import CameraModel

cv2 = pytest.importorskip("cv2")


def fixture():
    model = RGBDMotion(CameraModel(640, 480, 525, 525, 319.5, 239.5, "synthetic-exact"))
    rng = np.random.default_rng(7)
    points = rng.uniform([-1.3, -0.9, 2], [1.3, 0.9, 5], (120, 3))
    r, t = np.array([0.01, -0.02, 0.005]), np.array([-0.05, 0.01, 0.02])
    uv = cv2.projectPoints(points, r, t, model.intrinsic, None)[0][:, 0]
    estimate = model.solve(points, uv, 0.1)
    return model, points, r, t, estimate


def test_stationary_and_moving_object():
    _, points, r, t, estimate = fixture()
    assert estimate.state == "supported"
    current = cv2.Rodrigues(r)[0] @ points[0] + t
    assert np.linalg.norm(compensated_velocity(points[0], current, estimate, 0.1)) < 0.001
    moving = current + np.array([0.03, 0, -0.05])
    assert np.allclose(
        compensated_velocity(points[0], moving, estimate, 0.1), [0.3, 0, -0.5], atol=0.001
    )


def test_failure_epoch_and_no_guidance_claim():
    model, points, _, _, estimate = fixture()
    fail = model.solve(points[:3], np.zeros((3, 2)), 0.1)
    assert fail.epoch > estimate.epoch
    assert compensated_velocity(points[0], points[0], fail, 0.1) is None
    assert model.solve(points, np.zeros((120, 2)), 2).state == "timestamp_gap"
    image = np.zeros((480, 640, 3), np.uint8)
    assert model.update(image, np.ones((480, 640)), 1).state == "initializing"
    assert model.update(image, np.ones((480, 640)), 1.1).state == "texture_failure"
