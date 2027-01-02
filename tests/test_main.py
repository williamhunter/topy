#!/usr/bin/env python
"""Check that a problem can be solved with 'python -m topy'."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def run(folder, *args):
    return subprocess.run([sys.executable, "-m", "topy", *args], cwd=folder,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)


def test_solve(tmp_path):
    result = run(tmp_path, str(ROOT / "templates" / "minimal.tpd"))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "iterations" / "mbb_beam_minimal_010.png").is_file()


@pytest.mark.parametrize("args, message", [((), "filename"), (("no.tpd",), "can't find the file 'no.tpd'")])
def test_mistakes(tmp_path, args, message):
    result = run(tmp_path, *args)
    assert result.returncode == 2 and message in result.stderr
