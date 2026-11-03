"""Synthetic current-view evidence; no real navigation or participant outcomes."""

from dataclasses import replace

import numpy as np
import pytest

from echotouch.input import Frame
from echotouch.research.events import Track
from echotouch.vision.contracts import CameraModel, CameraMotion, Detection
from echotouch.vision.navigation import EventEstimator, suggest
from echotouch.vision.pipeline import PerceptionPipeline
from echotouch.vision.scene import SceneBuilder


def setup():
    camera = CameraModel(80, 24, 40, 40, 40, 12, "synthetic")
    return camera, PerceptionPipeline(camera), SceneBuilder(camera)


def build(pipeline, builder, t=0, z=3, motion=CameraMotion.UNKNOWN, healthy=True):
    f = Frame(t, np.zeros((24, 80, 3), np.uint8), np.full((24, 80), float(z)), np.ones((24, 80)))
    result = pipeline.process(
        f, (Detection((36, 4, 44, 20), "person", 0.9),), source_ok=healthy, motion=motion
    )
    return builder.build(f, result, motion)


def test_unknown_motion_has_fresh_frames_bounded_unaligned_memory():
    _, pipeline, builder = setup()
    first = build(pipeline, builder)
    for i in range(1, 20):
        scene = build(pipeline, builder, i * 0.1)
    assert scene.frame_id != first.frame_id
    assert scene.calibration_id == "synthetic"
    assert len(scene.history[0].samples) == 16
    assert len({p.frame_id for p in scene.history[0].samples}) == 16
    assert len(scene.occupancy) == 32
    assert all(
        c.evidence in {"unknown", "sampled_surface", "sampled_prefix"} for c in scene.occupancy
    )
    assert suggest(scene).state == "unavailable"


def test_stationary_history_and_guidance_require_independent_ground_body_evidence():
    _, pipeline, builder = setup()
    first = build(pipeline, builder, motion=CameraMotion.STATIONARY_VERIFIED)
    scene = build(pipeline, builder, 0.1, motion=CameraMotion.STATIONARY_VERIFIED)
    assert scene.frame_id == first.frame_id
    assert suggest(scene).state == "unavailable"
    guidance = suggest(scene, body_alignment_verified=True, ground_support_verified=True)
    assert guidance.state == "candidate"
    assert guidance.reason == "observed_region_only_not_verified_route"
    assert suggest(scene, body_alignment_verified=True).state == "unavailable"


def test_missing_depth_has_no_free_prefix_or_direction_and_explicit_failure():
    _, pipeline, builder = setup()
    scene = build(pipeline, builder, z=np.nan)
    assert all(c.evidence == "unknown" for c in scene.occupancy)
    assert all(r.candidate_observed_prefix_m == 0 for r in scene.regions)
    events = EventEstimator().step(scene)
    assert any(
        e.kind == "perception_unavailable" and e.evidence == "sensor_failure" for e in events
    )
    assert suggest(scene).state == "unavailable"


def test_unknown_camera_motion_cannot_create_predictive_events():
    _, pipeline, builder = setup()
    estimator = EventEstimator()
    for i in range(4):
        events = estimator.step(build(pipeline, builder, i * 0.1, 3 - i * 0.6))
    assert not any(e.evidence == "predicted" for e in events)
    assert any(e.kind == "rapid_apparent_range_change" for e in events)


def test_verified_stationary_repeated_approach_predicts_intersection():
    _, pipeline, builder = setup()
    estimator = EventEstimator()
    for i in range(3):
        events = estimator.step(
            build(pipeline, builder, i * 0.1, 2 - i * 0.1, CameraMotion.STATIONARY_VERIFIED)
        )
    predicted = [e for e in events if e.evidence == "predicted"]
    assert {e.kind for e in predicted} == {"approaching_camera", "potential_corridor_intersection"}
    assert next(e.ttc_s for e in predicted if e.ttc_s is not None) == pytest.approx(1.2)


def test_persistence_and_scene_timestamp_validation():
    _, pipeline, builder = setup()
    for i in range(12):
        scene = build(pipeline, builder, i * 0.1, 1)
    assert any(e.kind == "persistent_obstruction" for e in EventEstimator().step(scene))
    with pytest.raises(ValueError):
        build(pipeline, builder, 0.1)


def test_corridor_crossing_time_is_not_mislabeled_as_collision_time():
    _, pipeline, builder = setup()
    scene = build(pipeline, builder, motion=CameraMotion.STATIONARY_VERIFIED)
    track = Track("bicycle", (1.2, 2), 0, velocity_m_s=(-1, 0), category="vehicle")
    scene = replace(scene, objects=(track,))
    events = EventEstimator().step(scene)
    crossing = next(e for e in events if e.kind == "crossing_potential_corridor")
    assert crossing.time_to_event_s == pytest.approx(0.6)
    assert crossing.ttc_s is None
    assert not any(e.kind == "potential_corridor_intersection" for e in events)


def test_synthetic_yaw_sweep_does_not_become_object_motion_or_world_memory():
    camera, pipeline, builder = setup()
    estimator = EventEstimator()
    for index, yaw in enumerate((-0.3, 0, 0.3)):
        x, z = -3 * np.sin(yaw), 3 * np.cos(yaw)
        u = camera.cx + camera.fx * x / z
        f = Frame(
            index * 0.1, np.zeros((24, 80, 3), np.uint8), np.full((24, 80), z), np.ones((24, 80))
        )
        result = pipeline.process(
            f, (Detection((u - 4, 4, u + 4, 20), "obstacle", 0.9),), source_ok=True
        )
        scene = builder.build(f, result)
        events = estimator.step(scene)
        assert all(not t.motion_reliable for t in scene.objects)
        assert not any(e.evidence == "predicted" for e in events)
        assert suggest(scene).state == "unavailable"
