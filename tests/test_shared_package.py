"""The appraiser and the refinement loop share one package and one command."""

import os
from pathlib import Path
import subprocess
import sys

import pytest

import railscout
from railscout.cli import main

REPO = Path(__file__).resolve().parents[1]


def test_the_appraiser_runs_without_the_kernel_boundary_package(tmp_path):
    """GREG calls the appraiser from a bare checkout: importing it must not import the loop's dependency."""
    blocked = tmp_path / "adapters"
    blocked.mkdir()
    (blocked / "__init__.py").write_text("raise ImportError('the appraiser imported the loop dependency')\n")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(tmp_path), str(REPO)]))
    packet = REPO / "examples" / "project-source-packet"
    result = subprocess.run([sys.executable, "-m", "railscout", "verify", str(packet / "receipt.json"),
                             "--source-root", str(packet)], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_every_public_name_of_both_runtimes_resolves():
    for name in railscout.__all__:
        assert getattr(railscout, name) is not None, name
    with pytest.raises(AttributeError):
        railscout.not_a_name


def test_one_command_lists_both_runtimes(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    text = capsys.readouterr().out
    assert all(name in text for name in ("appraise", "verify", "cycle", "status", "compact"))
