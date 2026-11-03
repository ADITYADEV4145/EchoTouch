"""Shared recorded/live research dashboard template."""

from importlib.resources import files


def dashboard_template():
    return files("echotouch.web").joinpath("dashboard.html").read_text()
