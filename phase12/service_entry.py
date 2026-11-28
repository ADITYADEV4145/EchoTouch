"""Fixed uninstalled systemd entry; no shell interpolation or activation switches."""

import sys
import uuid

from phase12.deploy import main

if __name__ == "__main__":
    sys.argv = [
        sys.argv[0],
        "launch",
        "--config",
        "configs/phase12/live_rgb_diagnostic.json",
        "--output",
        "/var/lib/echotouch/" + str(uuid.uuid4()),
    ]
    main()
