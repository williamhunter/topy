#!/usr/bin/env python
"""Check the surface of 3D results that is saved in a 3MF or STL file."""
import xml.etree.ElementTree as ElementTree
import zipfile

import numpy as np
import pytest

import topy

VOID = 0.001


def read_3mf(fname):
    """Return the points and triangles in a 3MF file as arrays."""
    with zipfile.ZipFile(fname) as f:
        assert f.testzip() is None
        for name in ("[Content_Types].xml", "_rels/.rels"):
            ElementTree.fromstring(f.read(name))
        model = ElementTree.fromstring(f.read("3D/3dmodel.model"))
    assert model.get("unit") == "millimeter"
    ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    points = [[float(v.get(i)) for i in "xyz"] for v in model.iter(ns + "vertex")]
    triangles = [[int(t.get(i)) for i in ("v1", "v2", "v3")] for t in model.iter(ns + "triangle")]
    return np.array(points), np.array(triangles)


def read_stl(fname):
    """Return the points and triangles in a binary STL file as arrays."""
    data = fname.read_bytes()
    count = int.from_bytes(data[80:84], "little")
    assert len(data) == 84 + 50 * count
    facets = np.frombuffer(data, offset=84, dtype=[("normal", "<f4", 3), ("corners", "<f4", (3, 3)),
                                                   ("attribute", "<u2")])
    a, b, c = np.moveaxis(facets["corners"].astype(float), 1, 0)
    # The normals must have a length of 1 and agree with the triangles:
    normals = np.cross(b - a, c - a)
    np.testing.assert_allclose(facets["normal"] * np.linalg.norm(normals, axis=1)[:, None],
                               normals, atol=1e-5)
    # An STL file has no shared points, merge those in the same position:
    points, triangles = np.unique(facets["corners"].reshape(-1, 3), axis=0, return_inverse=True)
    return points.astype(float), triangles.reshape(-1, 3)


def surface(tmp_path, x, filetype="3mf", **kwargs):
    topy.create_3d_surface(x, prefix="test", iternum=1, time="none", dir=str(tmp_path),
                           filetype=filetype, **kwargs)
    read = {"3mf": read_3mf, "stl": read_stl}[filetype]
    points, triangles = read(tmp_path / ("test_001." + filetype))
    check_closed(triangles)
    return points, triangles


def check_closed(triangles):
    """Each triangle edge must be used exactly once in each direction."""
    edges = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    assert (edges[:, 0] != edges[:, 1]).all()
    assert len(np.unique(edges, axis=0)) == len(edges)
    assert set(map(tuple, edges)) == set(map(tuple, edges[:, ::-1]))


def volume(points, triangles):
    """Return the enclosed volume, positive if the triangles face outwards."""
    a, b, c = np.moveaxis(points[triangles], 1, 0)
    return (a * np.cross(b, c)).sum() / 6


def pieces(points, triangles):
    """Return the number of separate surfaces."""
    piece = np.arange(len(points))
    while True:
        lowest = piece.copy()
        np.minimum.at(lowest, triangles, piece[triangles].min(axis=1)[:, None])
        if (lowest == piece).all():
            return len(np.unique(piece))
        piece = lowest


def blocks(*slices, shape=(10, 10, 10)):
    x = np.full(shape, VOID)
    for block in slices:
        x[block] = 1
    return x


@pytest.mark.parametrize("filetype", ["3mf", "stl"])
@pytest.mark.parametrize("scale", [1, 2.5])
def test_solid(tmp_path, filetype, scale):
    points, triangles = surface(tmp_path, np.ones((3, 4, 5)), filetype, scale=scale)
    assert volume(points, triangles) == pytest.approx(60 * scale**3)
    np.testing.assert_allclose(points.min(axis=0), (0, -4 * scale, 0))
    np.testing.assert_allclose(points.max(axis=0), (5 * scale, 0, 3 * scale))


def test_empty(tmp_path):
    topy.create_3d_surface(np.full((3, 4, 5), VOID), dir=str(tmp_path))
    assert not list(tmp_path.iterdir())


def test_filetype(tmp_path):
    with pytest.raises(ValueError):
        topy.create_3d_surface(np.ones((3, 4, 5)), filetype="step", dir=str(tmp_path))


def test_position(tmp_path):
    # Different in each direction, in the same position as in 'create_msh':
    points, triangles = surface(tmp_path, blocks(np.s_[:3, 2:6, 5:10]))
    np.testing.assert_allclose(points.min(axis=0), (5, -6, 0), atol=0.01)
    np.testing.assert_allclose(points.max(axis=0), (10, -2, 3), atol=0.01)
    assert 50 < volume(points, triangles) < 60  # corners are cut off


def test_internal_void(tmp_path):
    x = np.ones((12, 12, 12))
    x[4:8, 4:8, 4:8] = VOID
    points, triangles = surface(tmp_path, x)
    assert pieces(points, triangles) == 2
    assert 12**3 - 4**3 < volume(points, triangles) < 12**3 - 50


@pytest.mark.parametrize("density", [1, 0.9])
def test_touching(tmp_path, density):
    edge = blocks(np.s_[2:6, 2:5, 2:5], np.s_[2:6, 5:8, 5:8]) * density
    assert pieces(*surface(tmp_path, edge)) == 1
    corner = blocks(np.s_[2:5, 2:5, 2:5], np.s_[5:8, 5:8, 5:8]) * density
    assert pieces(*surface(tmp_path, corner)) == 2


def test_thin_member(tmp_path):
    # One element thick, this must not disappear:
    points, triangles = surface(tmp_path, blocks(np.s_[:, 4:5, 4:5]))
    assert np.ptp(points[:, 2]) == 10
    assert volume(points, triangles) == pytest.approx(5, abs=0.1)


@pytest.mark.parametrize("filetype", ["3mf", "stl"])
def test_random(tmp_path, filetype):
    # Many ambiguous cases, and densities of exactly 0.5:
    for seed in range(40):
        x = np.random.default_rng(seed).random((5, 6, 7))
        x = [x, np.round(x), np.round(x * 4) / 4, (x > 0.8) * 1.0][seed % 4]
        points, triangles = surface(tmp_path, x, filetype)
        assert volume(points, triangles) > 0


@pytest.mark.parametrize("filetype", ["3mf", "stl"])
def test_smooth(tmp_path, filetype):
    x = blocks(np.s_[:5, 2:8, 2:8])
    rough, same = surface(tmp_path, x, filetype)
    points, triangles = surface(tmp_path, x, filetype, smooth=10, scale=2)
    points /= 2
    assert len(points) == len(rough) and len(triangles) == len(same)
    # The flat face at the domain's edge stays flat, the corners are rounded:
    assert points[:, 2].min() == 0
    assert (points[:, 2] == 0).sum() == (rough[:, 2] == 0).sum()
    centre = (5, -5, 0)
    assert np.linalg.norm(points - centre, axis=1).max() < np.linalg.norm(rough - centre, axis=1).max()
    assert volume(points, triangles) == pytest.approx(volume(rough, same), rel=0.05)


def test_smooth_solid(tmp_path):
    # Nothing to smooth, the whole domain is solid:
    points, triangles = surface(tmp_path, np.ones((3, 4, 5)), smooth=10)
    assert volume(points, triangles) == pytest.approx(60)


@pytest.mark.parametrize("smooth", [0, 10])
def test_volume_fraction(tmp_path, smooth):
    x = np.random.default_rng(0).random((5, 6, 7))
    fraction = topy.create_3d_surface(x, prefix="a", iternum=1, time="none", dir=str(tmp_path),
                                      scale=3, smooth=smooth)
    points, triangles = read_3mf(tmp_path / "a_001.3mf")
    assert fraction == pytest.approx(volume(points, triangles) / 3**3 / x.size)
    assert topy.create_3d_surface(np.zeros((3, 4, 5)), dir=str(tmp_path)) == 0


def test_optimise(tmp_path, caplog):
    t = topy.Topology(config={
        "PROB_TYPE": "comp", "PROB_NAME": "beam", "ETA": "0.5", "DOF_PN": 3,
        "VOL_FRAC": 0.5, "FILT_RAD": 1.5, "P_FAC": 3, "ELEM_K": "H8",
        "NUM_ELEM_X": 6, "NUM_ELEM_Y": 4, "NUM_ELEM_Z": 2, "NUM_ITER": 3,
        "FXTR_NODE_X": range(1, 6), "FXTR_NODE_Y": range(1, 6),
        "FXTR_NODE_Z": range(1, 6), "LOAD_NODE_Y": 35, "LOAD_VALU_Y": -1})
    t.set_top_params()
    topy.optimise(t, dir=str(tmp_path))
    assert [f.name for f in tmp_path.glob("*.3mf")] == ["beam_003.3mf"]
    assert not list(tmp_path.glob("*.stl"))
    points, triangles = read_3mf(tmp_path / "beam_003.3mf")
    check_closed(triangles)
    fractions = (0.5, t.desvars.mean(), volume(points, triangles) / 48)
    assert "Volume fraction: %.3f specified, %.3f elements, %.3f surface" % fractions in caplog.text
    # The surface of the final result:
    expected = surface(tmp_path, t.desvars)
    np.testing.assert_array_equal(points, expected[0])
    np.testing.assert_array_equal(triangles, expected[1])
