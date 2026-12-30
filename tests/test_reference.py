#!/usr/bin/env python
"""
Check results against those of the original ToPy (Python 2.7 with Pysparse).

'reference_py27.npz' holds the objective function values of the first 10
iterations and the densities after iteration 10, for each of the examples.
"""
from pathlib import Path

import numpy as np
import pytest

import topy

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = np.load(Path(__file__).with_name("reference_py27.npz"))
EXAMPLES = [
    "mbb_beam/beam_2d_reci",
    "heat/heat_2d_reci",
    "inverter/inverter_2d_eta03",
    "torque_arm/torque_arm_3d_etaopt_gsf",
    "heat/heat_3d_reci_flat_gsf_dquad",
]


@pytest.mark.parametrize("example", EXAMPLES)
def test_reference(example):
    t = topy.Topology()
    t.load_tpd_file(str(ROOT / "examples" / (example + ".tpd")))
    t.set_top_params()
    objective = []
    for _ in range(10):
        t.fea()
        t.sens_analysis()
        t.filter_sens_sigmund()
        t.update_desvars_oc()
        objective.append(t.objfval)

    name = example.split("/")[1]
    np.testing.assert_allclose(objective, REFERENCE[name + "_obj"], rtol=1e-6)
    np.testing.assert_allclose(t.desvars, REFERENCE[name + "_x"], atol=1e-6)
