"""Physical Astra removal/recovery check; saves diagnostics only, never images."""

import argparse
import json
import time
from pathlib import Path

from echotouch.sensors.stream import RGBStream
from echotouch.sensors.uvc import ASTRA_RGB, UVC


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--duration", type=float, default=150)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    stream = RGBStream(UVC, duration_s=args.duration, reconnect_attempts=10, backoff_s=1)
    events, absent, unavailable, ready, recovered = [], False, False, False, 0
    previous = None
    start = time.monotonic()
    stream.start()
    try:
        while time.monotonic() - start < args.duration:
            exists = Path(ASTRA_RGB).exists()
            snap = stream.snapshot()
            state = (exists, snap["state"], snap["available"])
            if state != previous:
                event = dict(
                    elapsed_s=time.monotonic() - start,
                    device_exists=exists,
                    state=snap["state"],
                    available=snap["available"],
                )
                events.append(event)
                print(json.dumps(event), flush=True)
                previous = state
            absent |= not exists
            unavailable |= absent and not snap["available"]
            try:
                observation, _ = stream.read(0.1)
            except TimeoutError:
                continue
            except StopIteration:
                break
            if not ready and snap["counters"]["valid_frames"] >= 10:
                ready = True
                print("READY: unplug only Astra, wait three seconds, reconnect", flush=True)
            if absent and observation.epoch >= 2:
                recovered += 1
            if recovered >= 10:
                break
    finally:
        stream.close()
    report = dict(
        physical_unplug_test=True,
        path_absence_observed=absent,
        unavailable_observed=unavailable,
        fresh_recovered_frames=recovered,
        status="PASS" if absent and unavailable and recovered >= 10 else "NOT VERIFIED",
        events=events,
        camera=stream.snapshot(),
    )
    (args.output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report), flush=True)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
