import ast
import types
from pathlib import Path

import pytest

from codescan.checks import (
    check_functions,
    check_long_lines,
    check_mutable_defaults,
    check_trailing_whitespace,
    check_unused_imports,
    parse_source,
)
from codescan.scanner import scan, scan_file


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


def test_scan_root_inside_skipped_dir_name(tmp_path: Path):
    # The project itself sits in a folder named "build"; only subfolders should be skipped.
    project = tmp_path / "build" / "proj"
    (project / "dist").mkdir(parents=True)
    (project / "a.py").write_text("def f():\n    return 1  \n")
    (project / "dist" / "b.py").write_text("def g():\n    pass\n")
    found = scan(project)
    assert {i.code for i in found} == {"CS002", "CS004"}
    assert all(Path(i.path).name == "a.py" for i in found)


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


def test_unused_import_detected():
    src = "import os\nfrom sys import path, argv\nprint(argv)\n"
    issues = check_unused_imports("f.py", src)
    assert codes(issues) == ["CS007", "CS007"]
    assert "'os'" in issues[0].message and "'path'" in issues[1].message


def test_used_imports_ok():
    src = "import os.path\nimport json as j\nfrom a import B\nx: 'B' = j.dumps(os.sep)\n"
    assert check_unused_imports("f.py", src) == []


def test_unused_import_exemptions():
    assert check_unused_imports("pkg/__init__.py", "import os\n") == []
    assert check_unused_imports("f.py", "from __future__ import annotations\n") == []
    assert check_unused_imports("f.py", "import os as os\nfrom a import *\n") == []
    assert check_unused_imports("f.py", "import os\n__all__ = ['os']\n") == []
    assert check_unused_imports("f.py", "def (:\n") == []


def test_null_byte_reported_not_crash(tmp_path: Path):
    f = tmp_path / "n.py"
    f.write_text("x = 1\x00\n")
    assert codes(scan_file(f)) == ["CS000"]


def patch_checks_parse(monkeypatch, fake_parse):
    """Replace ast.parse as seen by codescan.checks only.

    Patching the real ast module would also affect pytest, which uses ast to
    report failures, so a failing test would crash pytest instead of failing.
    """
    import codescan.checks as checks

    fake_ast = types.SimpleNamespace(**vars(ast))
    fake_ast.parse = fake_parse
    monkeypatch.setattr(checks, "ast", fake_ast)


def test_parse_value_error_handled(monkeypatch):
    # Python 3.9/3.10 raise ValueError (not SyntaxError) for null bytes; simulate it on any version.
    def boom(source):
        raise ValueError("source code string cannot contain null bytes")

    patch_checks_parse(monkeypatch, boom)
    assert codes(check_functions("f.py", "x = 1\n")) == ["CS000"]
    assert check_mutable_defaults("f.py", "x = 1\n") == []
    assert check_unused_imports("f.py", "x = 1\n") == []


def test_import_used_in_quoted_annotation():
    src = "from a import Foo, Bar\ndef f(x: 'list[Foo]') -> 'Bar | None':\n    return x\n"
    assert check_unused_imports("f.py", src) == []


def test_noqa_comments(tmp_path: Path):
    (tmp_path / "m.py").write_text(
        "import os  # noqa\n"
        "import re  # noqa: CS007\n"
        "import io  # noqa: E501\n"
        "import abc; x = '# noqa'\n"
    )
    assert [(i.line, i.code) for i in scan(tmp_path)] == [(3, "CS007"), (4, "CS007")]


def test_null_byte_in_quoted_annotation_is_not_a_crash(tmp_path: Path):
    f = tmp_path / "a.py"
    f.write_text('import os\ndef f(x: "a\\x00b"):\n    """Doc."""\n    return x\n')
    assert codes(scan_file(f)) == ["CS007"]  # `os` unused; the odd annotation is skipped


def test_quoted_annotation_value_error_handled(monkeypatch):
    # Python 3.9/3.10 raise ValueError for null bytes; simulate it for annotation parsing only.
    def fake_parse(source, mode="exec"):
        if mode == "eval":
            raise ValueError("source code string cannot contain null bytes")
        return ast.parse(source, mode=mode)

    patch_checks_parse(monkeypatch, fake_parse)
    src = "from a import Foo\ndef f(x: 'list[Foo]'):\n    return x\n"
    assert codes(check_unused_imports("f.py", src)) == ["CS007"]  # hint skipped, no crash


def test_scan_parses_each_file_once(tmp_path: Path, monkeypatch):
    (tmp_path / "a.py").write_text("import os\ndef f(x=[]):\n    pass\n")
    (tmp_path / "b.py").write_text("def g():\n    return 1\n")
    calls = []
    patch_checks_parse(
        monkeypatch, lambda src, **kw: calls.append(src) or ast.parse(src, **kw)
    )
    found = scan(tmp_path)
    assert len(calls) == 2  # one parse per file, shared by all AST checks
    assert {i.code for i in found} == {"CS004", "CS006", "CS007"}


def test_scan_syntax_error_reported_once(tmp_path: Path):
    f = tmp_path / "broken.py"
    f.write_text("def (:\n")
    assert codes(scan_file(f)) == ["CS000"]


def test_ast_checks_accept_pre_parsed_tree():
    src = "import os\ndef f(x=[]):\n    pass\n"
    tree = ast.parse(src)
    assert codes(check_functions("f.py", src, tree)) == ["CS004"]
    assert codes(check_mutable_defaults("f.py", src, tree)) == ["CS006"]
    assert codes(check_unused_imports("f.py", src, tree)) == ["CS007"]


@pytest.mark.parametrize("error", [RecursionError, MemoryError])
def test_too_deeply_nested_code_is_reported_not_crashing(monkeypatch, error):
    # Simulated: the depth that overflows the parser differs between Python versions.
    def overflow(*args, **kwargs):
        raise error

    monkeypatch.setattr(ast, "parse", overflow)
    tree, issues = parse_source("f.py", "X = 1\n")
    assert tree is None
    assert codes(issues) == ["CS000"]


def test_too_deeply_nested_quoted_annotation_does_not_crash(monkeypatch):
    tree = ast.parse('import os\nX: "int" = 1\n')

    def overflow(*args, **kwargs):
        raise RecursionError

    monkeypatch.setattr(ast, "parse", overflow)
    assert codes(check_unused_imports("f.py", "", tree)) == ["CS007"]
