import subprocess

import pytest


@pytest.fixture(scope="session")
def native_library(tmp_path_factory):
    path = tmp_path_factory.mktemp("firmware") / "wrist.so"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-shared",
            "-fPIC",
            "firmware/core/wrist.cpp",
            "-o",
            str(path),
        ],
        check=True,
    )
    return path
