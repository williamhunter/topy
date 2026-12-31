#!/usr/bin/env python
"""Check how values in ToPy problem definition (TPD) files are read."""
from pathlib import Path

import numpy as np
import pytest

from topy import elements
from topy.parser import _tpd2vec, config2dict, tpd_file2dict

ROOT = Path(__file__).resolve().parent.parent
MINIMAL = ROOT / "templates" / "minimal.tpd"


@pytest.mark.parametrize("text, expected", [
    ("", []),
    (" ", []),
    ("1; 5; 9", [1, 5, 9]),
    ("1; 5; 9;", [1, 5, 9]),
    ("1|13|4; 20; 25|28", [1, 5, 9, 13, 20, 25, 26, 27, 28]),
    ("5.5; 1.2@3; -1", [5.5, 1.2, 1.2, 1.2, -1]),
])
def test_values(text, expected):
    np.testing.assert_array_equal(_tpd2vec(text), expected)


@pytest.mark.parametrize("text", ["31, 65", "1; 5, 9", "1; 5x; 9", "1|5, 9", "1@2, 3"])
def test_wrong_values(text):
    with pytest.raises(ValueError, match="use semicolons"):
        _tpd2vec(text)


def test_minimal_file():
    d = tpd_file2dict(str(MINIMAL))
    assert d["FIX_DOF"].size == 22


def load(tmp_path, *lines):
    """Load minimal.tpd with extra lines, which replace those with the same keyword."""
    keywords = [line.split(":")[0].strip() for line in lines]
    original = [line for line in MINIMAL.read_text().splitlines()
                if line.split(":")[0].strip() not in keywords]
    fname = tmp_path / "test.tpd"
    fname.write_text("\n".join(original + list(lines)) + "\n")
    return tpd_file2dict(str(fname))


@pytest.mark.parametrize("line", ["PASV_ELEM: 31 65", "PASV_ELEM: 31\t65", "PASV_ELEM: 31, 65"])
def test_missing_semicolon(tmp_path, line):
    with pytest.raises(ValueError, match="use semicolons"):
        load(tmp_path, line)


@pytest.mark.parametrize("line", ["PASV_ELEM : 31 ; 65  # 1 2", "PASV_ELEM:31;65;"])
def test_allowed_spaces(tmp_path, line):
    np.testing.assert_array_equal(load(tmp_path, line)["PASV_ELEM"], [30, 64])


@pytest.mark.parametrize("keyword, suggestion", [
    ("FXTR_NOD_X", "FXTR_NODE_X"),
    ("PASIV_ELEM", "PASV_ELEM"),
    ("vol_frac", "VOL_FRAC"),
])
def test_misspelt_keyword(tmp_path, keyword, suggestion):
    message = "'%s' is not a ToPy keyword. Did you mean '%s'" % (keyword, suggestion)
    with pytest.raises(ValueError, match=message):
        load(tmp_path, keyword + ": 1")
    with pytest.raises(ValueError, match=message):
        config2dict({keyword: 1})


def test_unknown_keyword():
    with pytest.raises(ValueError, match="'COLOUR' is not a ToPy keyword.$"):
        config2dict({"COLOUR": 1})


@pytest.mark.parametrize("name", elements.__all__)
def test_element(tmp_path, name):
    d = load(tmp_path, "ELEM_K: " + name)
    assert d["ELEM_K"] is getattr(elements, name)


@pytest.mark.parametrize("name", ["Q44", "q4", "Q4bar", "elements.Q4", "[Q4][0]"])
def test_wrong_element(tmp_path, name):
    # The value must be a name in the list, it must never be run as code:
    with pytest.raises(ValueError, match="is not a ToPy element"):
        load(tmp_path, "ELEM_K: " + name)


@pytest.mark.parametrize("line", ["P_FAC: 1", "P_FAC : 3  # the same value"])
def test_duplicate_keyword(tmp_path, line):
    with pytest.raises(ValueError, match="'P_FAC' is specified more than once"):
        load(tmp_path, "P_FAC: 3", line)


@pytest.mark.parametrize("factor", ["P", "Q"])
@pytest.mark.parametrize("missing", ["MAX", "HOLD", "INCR", "CON"])
def test_incomplete_continuation(tmp_path, factor, missing):
    values = {"MAX": 5, "HOLD": 2, "INCR": 0.5, "CON": 1}
    lines = ["%s_%s: %s" % (factor, key, value) for key, value in values.items()]
    assert load(tmp_path, *lines)[factor + "_MAX"] == 5
    lines = [line for line in lines if missing not in line]
    with pytest.raises(ValueError, match="but %s_%s is missing" % (factor, missing)):
        load(tmp_path, *lines)


def test_all_keywords():
    # Uses all the common keywords:
    tpd_file2dict(str(ROOT / "docs" / "template.tpd"))


def test_numbers_in_name(tmp_path):
    assert load(tmp_path, "PROB_NAME: beam 60 20")["PROB_NAME"] == "beam6020"
