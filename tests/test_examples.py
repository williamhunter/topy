#!/usr/bin/env python
"""Test and benchmark examples."""
# This script handles both number of iterations and change stop criteria runs

# Import required modules:
from __future__ import print_function
from pathlib import Path

import pytest

import topy

# These run by default, all the others are marked as slow. To run the slow ones
# (some take hours), use 'pytest -m slow'.
QUICK = [
    "heat/heat_2d_reci",
    "inverter/inverter_2d_eta03",
    "mbb_beam/beam_2d_reci",
    "mbb_beam/beam_2d_reci_10_iters",
    "mbb_beam/beam_2d_reci_gsf",
    "t-piece/t-piece_2d_Q4_eta04_gsf",
    "torque_arm/torque_arm_3d_etaopt_gsf",
]


def _examples():
    """Return all the examples, those not in QUICK are marked as slow."""
    examples = []
    for path in sorted(Path("examples").rglob("*.tpd")):
        name = path.relative_to("examples").with_suffix("").as_posix()
        marks = () if name in QUICK else pytest.mark.slow
        examples.append(pytest.param(str(path), marks=marks))
    return examples


@pytest.mark.benchmark(
    group="param:filename", max_time=10, min_rounds=1,
)
@pytest.mark.parametrize("filename", _examples())
def test_optimise(filename, benchmark):
    # type: (str) -> None
    """Optimise the file at `filename`."""
    print("Optimizing file '%s'..." % filename)
    # Set up ToPy:
    t = topy.Topology()
    t.load_tpd_file(filename)
    t.set_top_params()
    benchmark.pedantic(topy.optimise, args=(t,), rounds=1, iterations=1)
