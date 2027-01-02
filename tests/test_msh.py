#!/usr/bin/env python
"""Check the mesh of the results that is saved in a Gmsh MSH file."""
import numpy as np
import pytest

import topy
from topy.visualisation import node_nums_2d, node_nums_3d


def read_msh(fname):
    """Return the nodes, elements and densities in an MSH file as arrays."""
    lines = fname.read_text().splitlines()

    def section(name, skip=1):
        start, end = lines.index("$" + name), lines.index("$End" + name)
        rows = np.array([line.split() for line in lines[start + 1 + skip:end]], dtype=float)
        assert int(lines[start + skip]) == len(rows)
        np.testing.assert_array_equal(rows[:, 0], np.arange(1, len(rows) + 1))
        return rows[:, 1:]

    return section("Nodes"), section("Elements").astype(int), section("ElementData", 8)[:, 0]


def mesh(tmp_path, x, **kwargs):
    topy.create_msh(x, prefix="test", iternum=1, time="none", dir=str(tmp_path), **kwargs)
    return read_msh(tmp_path / "test_001.msh")


@pytest.mark.parametrize("scale", [1, 2.5])
@pytest.mark.parametrize("shape", [(3, 4), (2, 3, 4)])
def test_mesh(tmp_path, shape, scale):
    x = np.random.default_rng(0).random(shape)
    nodes, elements, densities = mesh(tmp_path, x, scale=scale)
    dim = len(shape)
    assert len(nodes) == np.prod([n + 1 for n in shape])
    assert len(elements) == x.size
    assert set(elements[:, 0]) == {3 if dim == 2 else 5}
    np.testing.assert_array_equal(elements[:, 2], np.where(densities >= 0.5, 1, 2))
    for num, element in enumerate(elements, start=1):
        corners = element[4:]
        # Same nodes as in ToPy:
        numbers = node_nums_2d(4, 3, num) if dim == 2 else node_nums_3d(4, 3, 2, num)
        assert sorted(corners) == sorted(numbers)
        # The density must be that of the array entry at the same position:
        points = nodes[corners - 1]
        column, row, layer = points.mean(axis=0) / scale * (1, -1, 1)
        index = (int(row), int(column)) if dim == 2 else (int(layer), int(row), int(column))
        assert densities[num - 1] == pytest.approx(x[index], abs=1e-6)
        # Edges from the first corner along each axis, volume must be positive:
        edges = [points[1] - points[0], points[3] - points[0],
                 points[4] - points[0] if dim == 3 else (0, 0, scale)]
        assert np.linalg.det(edges) == pytest.approx(scale**3)


def same_grid(grid, result):
    """Check that the nodes and elements in two MSH files are the same."""
    def section(lines, name):
        return lines[lines.index("$" + name) + 2:lines.index("$End" + name)]

    grid, result = grid.read_text().splitlines(), result.read_text().splitlines()
    assert "$ElementData" not in grid and "$PhysicalNames" not in grid
    assert section(grid, "Nodes") == section(result, "Nodes")
    # Number, type, no tags and the nodes, a result also has two tags:
    grid, result = section(grid, "Elements"), section(result, "Elements")
    assert len(grid) == len(result)
    for a, b in zip(grid, result):
        a, b = a.split(), b.split()
        assert a[:2] == b[:2] and a[2] == "0" and a[3:] == b[5:]


@pytest.mark.parametrize("size", [(4, 3), (4, 3, 2)])
def test_grid(tmp_path, size):
    topy.create_grid_msh(str(tmp_path / "grid"), *size)
    mesh(tmp_path, np.ones(size[::-1]))
    same_grid(tmp_path / "grid.msh", tmp_path / "test_001.msh")


def test_old_names(tmp_path, capsys):
    topy.create_2d_msh(4, 3, str(tmp_path / "old2d"))
    topy.create_3d_msh(4, 3, 2, str(tmp_path / "old3d"))
    assert capsys.readouterr().out.count("use 'create_grid_msh' instead") == 2
    topy.create_grid_msh(str(tmp_path / "new2d"), 4, 3)
    topy.create_grid_msh(str(tmp_path / "new3d"), 4, 3, 2)
    for dim in ("2d", "3d"):
        assert (tmp_path / ("old%s.msh" % dim)).read_text() == (tmp_path / ("new%s.msh" % dim)).read_text()


@pytest.mark.parametrize("nelz, images", [(0, "*.png"), (2, "*.vtk")])
def test_optimise(tmp_path, nelz, images):
    config = {
        "PROB_TYPE": "comp", "PROB_NAME": "beam", "ETA": "0.5", "DOF_PN": 2,
        "VOL_FRAC": 0.5, "FILT_RAD": 1.5, "P_FAC": 3, "ELEM_K": "Q4",
        "NUM_ELEM_X": 6, "NUM_ELEM_Y": 4, "NUM_ELEM_Z": nelz, "NUM_ITER": 2,
        "FXTR_NODE_X": range(1, 6), "FXTR_NODE_Y": range(1, 6),
        "LOAD_NODE_Y": 35, "LOAD_VALU_Y": -1}
    if nelz:
        config.update(DOF_PN=3, ELEM_K="H8", FXTR_NODE_Z=range(1, 6))
    t = topy.Topology(config=config)
    t.set_top_params()
    topy.optimise(t, dir=str(tmp_path))
    assert len(list(tmp_path.glob(images))) == 2
    assert [f.name for f in tmp_path.glob("*.msh")] == ["beam_002.msh"]
    densities = read_msh(tmp_path / "beam_002.msh")[2]
    assert densities.mean() == pytest.approx(t.desvars.mean(), abs=1e-5)
