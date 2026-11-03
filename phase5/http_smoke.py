"""Loopback integration check; synthetic pixels, no sensor/hardware access."""

import json
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from echotouch.live import Dashboard
from echotouch.sensors.orbbec import Observation, Sample


def main():
    with tempfile.TemporaryDirectory(prefix="echotouch-http-") as root:
        dashboard = Dashboard(Path(root), {})
        port = dashboard.serve(0)
        base = f"http://127.0.0.1:{port}"

        def get(route):
            with urllib.request.urlopen(base + route, timeout=2) as response:
                return response.read()

        def post(body, origin=None):
            request = urllib.request.Request(
                base + "/api/record",
                data=json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    **({"Origin": origin} if origin else {}),
                },
            )
            with urllib.request.urlopen(request, timeout=2) as response:
                return json.loads(response.read())

        try:
            assert b"EchoTouch" in get("/")
            assert json.loads(get("/api/state"))["has_depth"] is False
            try:
                get("/depth.png")
                raise AssertionError("missing depth must return 404")
            except urllib.error.HTTPError as exc:
                assert exc.code == 404
            for body, origin, status in (
                ([], None, 400),
                ({"enabled": 1}, None, 400),
                ({"enabled": True}, "https://example.invalid", 403),
            ):
                try:
                    post(body, origin)
                    raise AssertionError("invalid write accepted")
                except urllib.error.HTTPError as exc:
                    assert exc.code == status
            assert post({"enabled": True})["recording"]
            raw = np.array([[0, 1500], [65535, 2500]], dtype=np.uint16)
            obs = Observation(
                None, Sample(raw, 1, 0, 0.5, 0.001), 1, "depth_only", "unavailable", 0
            )
            dashboard.update(obs, {"sensor_status": "depth_only"}, {})
            assert get("/depth.png").startswith(b"\x89PNG")
            assert np.isclose(json.loads(get("/api/pixel?x=1&y=0"))["axial_depth_m"], 1.5)
            assert json.loads(get("/api/pixel?x=0&y=0"))["axial_depth_m"] is None
            assert not post({"enabled": False})["recording"]
            assert (Path(root) / "recording-0001/index.jsonl").exists()
            print(
                json.dumps(
                    {
                        "status": "passed",
                        "scope": "synthetic loopback HTTP/recording",
                        "physical_output": False,
                    }
                )
            )
        finally:
            dashboard.close()


if __name__ == "__main__":
    main()
