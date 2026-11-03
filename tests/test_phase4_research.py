from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Cue
from echotouch.research.metrics import evaluate
from echotouch.research.scenarios import Hazard, generate
from phase4.calibration import NoAmplification
from phase4.regression import attribution, replay


def test_attribution_active_window_and_deadline():
    hazard = Hazard("h", "main", 1, 3, 1.8, ((1, 1),))
    early = Cue(0.8, 1, ("main",), 0.8, 1)
    late = Cue(2, 1, ("main",), 0.8, 1)
    event = attribution(hazard, [early, late], [])
    assert event["outcome"] == "late" and event["early_actor_cues"] == 1
    assert evaluate((early, late), (hazard,), 4).deadline_misses == 1
    exact = Cue(1.8, 1, ("main",), 0.8, 1)
    assert attribution(hazard, [exact], [])["outcome"] == "timely"
    wrong = Cue(1.5, 3, ("main",), 0.8, 1)
    assert attribution(hazard, [wrong], [])["outcome"] == "missed"


def test_replay_deterministic_and_no_confidence_amplification():
    seq = generate("approaching", 3000, "development")
    model = ReliabilityCalibrator.fit(list(seq.calibration_labels), split="development")
    capped = NoAmplification(model)
    for q in [0, 0.1, 0.3, 0.7, 1]:
        assert capped.predict(q) <= q
    a, trace = replay(seq, 4, 3, model)
    b, other = replay(seq, 4, 3, model)
    assert a == b and trace == other
    assert len(trace) == len(seq.snapshots)
