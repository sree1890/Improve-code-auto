"""Individual checks. Each check returns a list of Issue.

Text checks take (path, source). AST checks take (path, source, tree): the scanner
parses each file once with parse_source() and passes the same tree to all of them.
"""

import ast
from dataclasses import dataclass
from typing import Optional

MAX_LINE_LENGTH = 100
MAX_FUNCTION_LINES = 50


@dataclass(frozen=True)
class Issue:
    """One problem found in a file: where it is, its CSxxx code and a message."""

    path: str
    line: int
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.code} {self.message}"


def check_long_lines(path: str, source: str) -> list[Issue]:
    """Flag lines longer than MAX_LINE_LENGTH (CS001)."""
    issues = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if len(line) > MAX_LINE_LENGTH:
            issues.append(
                Issue(path, lineno, "CS001", f"line too long ({len(line)} > {MAX_LINE_LENGTH})")
            )
    return issues


def check_trailing_whitespace(path: str, source: str) -> list[Issue]:
    """Flag lines ending in whitespace (CS002)."""
    issues = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if line != line.rstrip():
            issues.append(Issue(path, lineno, "CS002", "trailing whitespace"))
    return issues


def parse_source(path: str, source: str) -> tuple[Optional[ast.Module], list[Issue]]:
    """Parse source once for all AST checks.

    Return (tree, []) on success, or (None, [CS000 issue]) if the source does not parse.
    """
    try:
        return ast.parse(source), []
    except SyntaxError as exc:
        return None, [Issue(path, exc.lineno or 1, "CS000", f"syntax error: {exc.msg}")]
    except ValueError as exc:  # older Pythons (3.9, 3.10) raise this for null bytes
        return None, [Issue(path, 1, "CS000", f"syntax error: {exc}")]
    except (RecursionError, MemoryError):  # code nested too deeply for the parser
        return None, [Issue(path, 1, "CS000", "could not parse: code is nested too deeply")]


def check_functions(
    path: str, source: str, tree: Optional[ast.Module] = None
) -> list[Issue]:
    """Flag long functions (CS003), missing docstrings (CS004) and bare excepts (CS005)."""
    if tree is None:
        tree, errors = parse_source(path, source)
        if tree is None:
            return errors

    issues = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION_LINES:
                issues.append(
                    Issue(path, node.lineno, "CS003",
                          f"function '{node.name}' is {length} lines (max {MAX_FUNCTION_LINES})")
                )
            if not node.name.startswith("_") and ast.get_docstring(node) is None:
                issues.append(
                    Issue(path, node.lineno, "CS004", f"function '{node.name}' has no docstring")
                )
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(Issue(path, node.lineno, "CS005", "bare 'except:' clause"))
    return issues


MUTABLE_DEFAULT_NODES = (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
MUTABLE_DEFAULT_CALLS = {"list", "dict", "set", "defaultdict", "deque"}


def _is_mutable_default(node: ast.expr) -> bool:
    """Return True if a default-value expression builds a mutable object."""
    if isinstance(node, MUTABLE_DEFAULT_NODES):
        return True
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in MUTABLE_DEFAULT_CALLS
    )


def check_mutable_defaults(
    path: str, source: str, tree: Optional[ast.Module] = None
) -> list[Issue]:
    """Flag functions whose default arguments are mutable (shared between calls)."""
    if tree is None:
        tree, _ = parse_source(path, source)
        if tree is None:
            return []  # reported as CS000 by check_functions / the scanner

    issues = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            defaults = node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
            for default in defaults:
                if _is_mutable_default(default):
                    name = getattr(node, "name", "<lambda>")
                    issues.append(
                        Issue(path, default.lineno, "CS006",
                              f"mutable default argument in '{name}'")
                    )
    return issues


def _names_in_quoted_annotations(tree: ast.AST) -> set[str]:
    """Return names used inside string annotations such as "list[Foo]"."""
    names: set[str] = set()
    for node in ast.walk(tree):
        for field in ("annotation", "returns"):
            annotation = getattr(node, field, None)
            if annotation is None:
                continue
            for part in ast.walk(annotation):
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    try:
                        parsed = ast.parse(part.value, mode="eval")
                    except (SyntaxError, ValueError, RecursionError, MemoryError):
                        continue
                    names.update(n.id for n in ast.walk(parsed) if isinstance(n, ast.Name))
    return names


def check_unused_imports(
    path: str, source: str, tree: Optional[ast.Module] = None
) -> list[Issue]:
    """Flag imported names that are never used (skipped in __init__.py re-export modules)."""
    if path.replace("\\", "/").rsplit("/", 1)[-1] == "__init__.py":
        return []
    if tree is None:
        tree, _ = parse_source(path, source)
        if tree is None:
            return []  # reported as CS000 by check_functions / the scanner

    imported: dict[str, int] = {}
    used = _names_in_quoted_annotations(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                if alias.asname != alias.name:  # `import x as x` marks an explicit re-export
                    imported.setdefault(name, node.lineno)
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name != "*" and alias.asname != alias.name:
                    imported.setdefault(alias.asname or alias.name, node.lineno)
        elif isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            used.add(node.value)  # covers __all__ entries and string annotations
    return [
        Issue(path, lineno, "CS007", f"'{name}' imported but unused")
        for name, lineno in imported.items()
        if name not in used
    ]


# Checks that only need the source text: check(path, source).
TEXT_CHECKS = [
    check_long_lines,
    check_trailing_whitespace,
]

# Checks that need the syntax tree: check(path, source, tree). The scanner parses each
# file once and passes the same tree to all of them.
AST_CHECKS = [
    check_functions,
    check_mutable_defaults,
    check_unused_imports,
]

ALL_CHECKS = TEXT_CHECKS + AST_CHECKS
