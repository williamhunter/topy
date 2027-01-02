#!/usr/bin/env python
"""Check the outline of 2D results that is saved in a DXF file."""
import numpy as np
import pytest

import topy


def read_dxf(fname):
    """Return the closed polylines in a DXF file as a list of arrays."""
    lines = fname.read_text().splitlines()
    pairs = [(int(code), value) for code, value in zip(lines[::2], lines[1::2])]
    assert pairs[-1] == (0, "EOF")
    loops = []
    for i, pair in enumerate(pairs):
        if pair == (0, "POLYLINE"):
            assert (70, "1") in pairs[i:i + 7]  # closed
            loops.append([])
        elif pair == (0, "VERTEX"):
            vertex = dict(pairs[i + 1:i + 5])
            loops[-1].append((float(vertex[10]), float(vertex[20])))
    return [np.array(loop) for loop in loops]


def area(loop):
    x, y = loop.T
    return abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)) / 2


def outline(tmp_path, x, **kwargs):
    topy.create_2d_dxf(x, prefix="test", iternum=1, time="none", dir=str(tmp_path), **kwargs)
    return read_dxf(tmp_path / "test_001.dxf")


@pytest.mark.parametrize("scale", [1, 5])
def test_solid(tmp_path, scale):
    loop, = outline(tmp_path, np.ones((3, 4)), scale=scale)
    corners = {(0, 0), (4 * scale, 0), (4 * scale, -3 * scale), (0, -3 * scale)}
    assert len(loop) == 4 and {tuple(p) for p in loop} == corners


def test_empty(tmp_path):
    assert outline(tmp_path, np.zeros((3, 4))) == []


def test_hole(tmp_path):
    x = np.ones((20, 30))
    x[5:15, 10:20] = 0.001
    loops = sorted(outline(tmp_path, x), key=area)
    assert len(loops) == 2
    assert area(loops[1]) == 600
    assert area(loops[0]) == pytest.approx(98, abs=0.1)  # half an element less at each corner
    np.testing.assert_allclose(loops[0].min(axis=0), (10, -15), atol=0.01)
    np.testing.assert_allclose(loops[0].max(axis=0), (20, -5), atol=0.01)


def test_volume_fraction(tmp_path):
    x = np.ones((20, 30))
    x[5:15, 10:20] = 0.001
    fraction = topy.create_2d_dxf(x, prefix="a", iternum=1, time="none", dir=str(tmp_path), scale=3)
    assert fraction == pytest.approx((600 - 98) / 600, abs=0.001)
    assert topy.create_2d_dxf(np.zeros((3, 4)), dir=str(tmp_path)) == 0


def test_position(tmp_path):
    x = np.zeros((10, 10))
    x[:3, :4] = 1  # upper left corner
    loop, = outline(tmp_path, x)
    np.testing.assert_allclose(loop.min(axis=0), (0, -3))
    np.testing.assert_allclose(loop.max(axis=0), (4, 0))


def test_optimise(tmp_path, caplog):
    t = topy.Topology(config={
        "PROB_TYPE": "comp", "PROB_NAME": "beam", "ETA": "0.5", "DOF_PN": 2,
        "VOL_FRAC": 0.5, "FILT_RAD": 1.5, "P_FAC": 3, "ELEM_K": "Q4",
        "NUM_ELEM_X": 12, "NUM_ELEM_Y": 4, "NUM_ELEM_Z": 0, "NUM_ITER": 3,
        "FXTR_NODE_X": range(1, 6), "FXTR_NODE_Y": 65, "LOAD_NODE_Y": 1,
        "LOAD_VALU_Y": -1})
    t.set_top_params()
    topy.optimise(t, dir=str(tmp_path))
    assert len(list(tmp_path.glob("*.png"))) == 3
    assert [f.name for f in tmp_path.glob("*.dxf")] == ["beam_003.dxf"]
    assert read_dxf(tmp_path / "beam_003.dxf")
    assert "Volume fraction: 0.500 specified, 0.500 elements, " in caplog.text
