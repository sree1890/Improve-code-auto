"""Tests for how source files are decoded."""

import pytest

from codescan.scanner import scan_file


@pytest.mark.parametrize("data", [
    b"\xef\xbb\xbfX = 1\n",
    b"# -*- coding: latin-1 -*-\nNAME = '\xe9'\n",
])
def test_valid_encodings_are_clean(tmp_path, data):
    """A UTF-8 BOM or a coding declaration is not an error."""
    path = tmp_path / "mod.py"
    path.write_bytes(data)
    assert scan_file(path) == []


@pytest.mark.parametrize("data", [
    b"NAME = '\xe9'\n",
    b"X = 1\nY = 2\nNAME = '\xe9'\n",
    b"# coding: no-such-codec\n",
    b"# coding: rot13\n",
    b"\xef\xbb\xbf# coding: latin-1\n",
])
def test_undecodable_files_are_reported(tmp_path, data):
    """Bad bytes or a bad declaration give CS000 instead of crashing."""
    path = tmp_path / "mod.py"
    path.write_bytes(data)
    assert [i.code for i in scan_file(path)] == ["CS000"]
