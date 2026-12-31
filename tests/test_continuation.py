#!/usr/bin/env python
"""Check how the penalty factors increase during a run."""
import pytest

import topy

CONFIG = {
    "PROB_TYPE": "comp", "PROB_NAME": "beam", "ETA": "0.5", "DOF_PN": 2,
    "VOL_FRAC": 0.5, "FILT_RAD": 1.5, "P_FAC": 1, "ELEM_K": "Q4",
    "NUM_ELEM_X": 12, "NUM_ELEM_Y": 4, "NUM_ELEM_Z": 0, "NUM_ITER": 8,
    "FXTR_NODE_X": range(1, 6), "FXTR_NODE_Y": 65, "LOAD_NODE_Y": 1,
    "LOAD_VALU_Y": -1}


def factors(factor, **kwargs):
    """Return the values of penalty factor 'p' or 'q' after each iteration."""
    t = topy.Topology(config=dict(CONFIG, **kwargs))
    t.set_top_params()
    values = []
    for _ in range(CONFIG["NUM_ITER"]):
        t.fea()
        t.sens_analysis()
        t.filter_sens_sigmund()
        t.update_desvars_oc()
        values.append(getattr(t, factor))
    return values


@pytest.mark.parametrize("factor", ["p", "q"])
@pytest.mark.parametrize("maximum, incr, con, expected", [
    (2, 0.5, 1, [1, 1, 1.5, 2, 2, 2, 2, 2]),
    (2, 0.5, 2, [1, 1, 1.5, 1.5, 2, 2, 2, 2]),
    (2, 0.4, 1, [1, 1, 1.4, 1.8, 2, 2, 2, 2]),  # last increment is smaller
])
def test_reaches_maximum(factor, maximum, incr, con, expected):
    f = factor.upper()
    values = factors(factor, **{f + "_FAC": 1, f + "_MAX": maximum, f + "_HOLD": 2,
                                f + "_INCR": incr, f + "_CON": con})
    assert values == pytest.approx(expected)


def test_constant():
    assert factors("p", P_FAC=3) == [3] * 8
