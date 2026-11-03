"""Smoothed histogram of observation correctness, never hazard probability."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ReliabilityCalibrator:
    successes: tuple[int, ...]
    counts: tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.counts or len(self.counts) != len(self.successes):
            raise ValueError("calibration bins must match")
        if any(
            type(n) is not int or type(k) is not int or not 0 <= k <= n
            for k, n in zip(self.successes, self.counts, strict=True)
        ):
            raise ValueError("invalid bin counts")

    @staticmethod
    def _index(confidence: float, bins: int) -> int:
        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError("confidence must be in [0,1]")
        return min(int(confidence * bins), bins - 1)

    @classmethod
    def fit(
        cls, samples: list[tuple[float, bool]], *, split: str, bins: int = 5
    ) -> "ReliabilityCalibrator":
        if split != "development" or not samples or type(bins) is not int or bins < 1:
            raise ValueError("fit requires nonempty development-only labels and valid bins")
        counts, successes = [0] * bins, [0] * bins
        for confidence, correct in samples:
            if type(correct) is not bool:
                raise ValueError("correctness labels must be explicit booleans")
            index = cls._index(confidence, bins)
            counts[index] += 1
            successes[index] += int(correct)
        return cls(tuple(successes), tuple(counts))

    def predict(self, confidence: float) -> float:
        index = self._index(confidence, len(self.counts))
        if self.counts[index] == 0:
            return confidence  # Preserve raw value for unseen bins; no evidence of correction.
        return (self.successes[index] + 1) / (self.counts[index] + 2)
