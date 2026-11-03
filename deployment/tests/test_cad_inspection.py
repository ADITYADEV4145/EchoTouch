import struct

import pytest

from deployment.inspect_cad import inspect


def mesh(vertices):
    # Normal deliberately larger than every vertex: it must not affect the box.
    return bytes(80) + struct.pack("<I12fH", 1, 900, 900, 900, *vertices, 0)


def test_vertices_and_step_units_do_not_imply_physical_fit():
    result = inspect(
        mesh([0, 0, 0, 1, 2, 3, -1, -2, -3]),
        b"SI_UNIT ( .MILLI., .METRE. )",
    )
    assert result["extent_coordinate_units"] == [2, 4, 6]
    assert result["associated_step_declares_mm"]
    assert not result["stl_units_intrinsically_known"]
    assert not result["assembly_fit_checked"]


@pytest.mark.parametrize("data", [b"", bytes(84), bytes(85), b"solid ASCII STL"])
def test_invalid_stl_rejected(data):
    with pytest.raises(ValueError):
        inspect(data, b"")


def test_nonfinite_vertex_and_unknown_units():
    with pytest.raises(ValueError):
        inspect(mesh([0, 0, float("nan"), 1, 2, 3, -1, -2, -3]), b"")
    result = inspect(mesh([0] * 9), b"unresolved units")
    assert not result["associated_step_declares_mm"]
