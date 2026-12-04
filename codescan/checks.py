"""Individual checks. Each check takes source text and returns a list of Issue."""

import ast
from dataclasses import dataclass

MAX_LINE_LENGTH = 100
MAX_FUNCTION_LINES = 50


@dataclass(frozen=True)
class Issue:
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


def check_functions(path: str, source: str) -> list[Issue]:
    """Flag long functions, missing docstrings and bare excepts."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [Issue(path, exc.lineno or 1, "CS000", f"syntax error: {exc.msg}")]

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


ALL_CHECKS = [check_long_lines, check_trailing_whitespace, check_functions]
