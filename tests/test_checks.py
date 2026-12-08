from pathlib import Path

from codescan.checks import (
    check_functions,
    check_long_lines,
    check_mutable_defaults,
    check_trailing_whitespace,
)
from codescan.scanner import scan


def codes(issues):
    return [i.code for i in issues]


def test_long_line_detected():
    assert codes(check_long_lines("f.py", "x = '" + "a" * 120 + "'\n")) == ["CS001"]


def test_short_line_ok():
    assert check_long_lines("f.py", "x = 1\n") == []


def test_trailing_whitespace_detected():
    assert codes(check_trailing_whitespace("f.py", "x = 1  \n")) == ["CS002"]


def test_missing_docstring_and_bare_except():
    src = "def run():\n    try:\n        pass\n    except:\n        pass\n"
    assert set(codes(check_functions("f.py", src))) == {"CS004", "CS005"}


def test_private_function_needs_no_docstring():
    assert check_functions("f.py", "def _helper():\n    return 1\n") == []


def test_long_function_flagged():
    body = "\n".join("    x = 1" for _ in range(60))
    src = f'def big():\n    """doc"""\n{body}\n'
    assert "CS003" in codes(check_functions("f.py", src))


def test_syntax_error_reported():
    assert codes(check_functions("f.py", "def (:\n")) == ["CS000"]


def test_scan_directory(tmp_path: Path):
    (tmp_path / "a.py").write_text("def f():\n    return 1  \n")
    (tmp_path / "skip").mkdir()
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "b.py").write_text("def g():\n    pass\n")
    found = scan(tmp_path)
    assert {i.code for i in found} == {"CS002", "CS004"}
    assert all("__pycache__" not in i.path for i in found)


def test_codescan_is_clean_on_itself():
    package = Path(__file__).resolve().parent.parent / "codescan"
    assert scan(package) == []


def test_mutable_defaults_flagged():
    src = "def f(a=[], b={}, *, c=set(), d=dict()):\n    return a\n"
    assert codes(check_mutable_defaults("f.py", src)) == ["CS006"] * 4


def test_mutable_default_in_lambda_and_async():
    src = "g = lambda x=[]: x\nasync def h(y=[i for i in range(3)]):\n    return y\n"
    assert codes(check_mutable_defaults("f.py", src)) == ["CS006", "CS006"]


def test_immutable_defaults_ok():
    src = "def f(a=None, b=(), c=1, d='x', e=frozenset()):\n    return a\n"
    assert check_mutable_defaults("f.py", src) == []


def test_mutable_defaults_ignores_syntax_error():
    assert check_mutable_defaults("f.py", "def (:\n") == []
