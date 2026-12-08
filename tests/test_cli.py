"""Tests for the command-line interface (codescan.cli and python -m codescan)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from codescan import __version__
from codescan.cli import main

CLEAN = 'def f():\n    """Doc."""\n    return 1\n'
DIRTY = "def f():\n    return 1  \n"  # CS004 on line 1, CS002 on line 2


@pytest.fixture
def clean_dir(tmp_path: Path) -> Path:
    (tmp_path / "ok.py").write_text(CLEAN)
    return tmp_path


@pytest.fixture
def dirty_dir(tmp_path: Path) -> Path:
    (tmp_path / "bad.py").write_text(DIRTY)
    return tmp_path


def test_clean_project_exits_0(clean_dir, capsys):
    assert main([str(clean_dir)]) == 0
    assert capsys.readouterr().out.strip() == "0 issue(s) found"


def test_issues_exit_1_and_are_printed(dirty_dir, capsys):
    assert main([str(dirty_dir)]) == 1
    out = capsys.readouterr().out.splitlines()
    bad = str(dirty_dir / "bad.py")
    assert out[:2] == [
        f"{bad}:1: CS004 function 'f' has no docstring",
        f"{bad}:2: CS002 trailing whitespace",
    ]
    assert out[-1] == "2 issue(s) found"


def test_missing_path_exits_2(tmp_path, capsys):
    missing = tmp_path / "nope"
    assert main([str(missing)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == f"error: {missing} does not exist"


def test_json_output(dirty_dir, capsys):
    assert main([str(dirty_dir), "--json"]) == 1
    data = json.loads(capsys.readouterr().out)  # whole output must be valid JSON
    bad = str(dirty_dir / "bad.py")
    assert data == [
        {"path": bad, "line": 1, "code": "CS004", "message": "function 'f' has no docstring"},
        {"path": bad, "line": 2, "code": "CS002", "message": "trailing whitespace"},
    ]


def test_json_output_when_clean(clean_dir, capsys):
    assert main([str(clean_dir), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_single_file_argument(dirty_dir, capsys):
    assert main([str(dirty_dir / "bad.py")]) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "2 issue(s) found"


def test_non_python_file_is_ignored(tmp_path, capsys):
    (tmp_path / "notes.txt").write_text("trailing   \n")
    assert main([str(tmp_path / "notes.txt")]) == 0
    assert capsys.readouterr().out.strip() == "0 issue(s) found"


def test_default_path_is_current_directory(dirty_dir, monkeypatch, capsys):
    monkeypatch.chdir(dirty_dir)
    assert main([]) == 1
    assert "bad.py:2: CS002" in capsys.readouterr().out


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"codescan {__version__}"


def test_unknown_option_is_usage_error(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--no-such-flag"])
    assert exc.value.code == 2
    assert "usage: codescan" in capsys.readouterr().err


@pytest.mark.parametrize("fixture, expected", [("clean_dir", 0), ("dirty_dir", 1)])
def test_python_dash_m_propagates_exit_code(fixture, expected, request):
    target = request.getfixturevalue(fixture)
    result = subprocess.run(
        [sys.executable, "-m", "codescan", str(target)],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parent.parent,
    )
    assert result.returncode == expected, result.stderr
