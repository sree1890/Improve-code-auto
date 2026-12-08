"""Walk a directory and run all checks over Python files."""

import io
import re
import tokenize
from pathlib import Path

from .checks import AST_CHECKS, TEXT_CHECKS, Issue, parse_source

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist"}
NOQA = re.compile(r"#\s*noqa\b(?::\s*(?P<codes>[A-Z]+\d+(?:[,\s]+[A-Z]+\d+)*))?", re.IGNORECASE)


def iter_python_files(root: Path):
    """Yield .py files under root, skipping common non-source directories.

    Only directories *below* root are matched against SKIP_DIRS, so a project that
    itself lives inside a folder named e.g. ``build`` or ``dist`` is still scanned.
    """
    if root.is_file():
        if root.suffix == ".py":
            yield root
        return
    for path in sorted(root.rglob("*.py")):
        if not SKIP_DIRS.intersection(path.relative_to(root).parts):
            yield path


def noqa_lines(source: str) -> dict[int, set[str]]:
    """Map line numbers with a noqa comment to its codes (an empty set means all)."""
    found: dict[int, set[str]] = {}
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            match = NOQA.search(token.string) if token.type == tokenize.COMMENT else None
            if match:
                codes = re.findall(r"[A-Z]+\d+", (match["codes"] or "").upper())
                found[token.start[0]] = set(codes)
    except (tokenize.TokenError, SyntaxError):
        pass  # keep the comments read before the broken part
    return found


def scan_file(path: Path) -> list[Issue]:
    """Run every check on a single file, parsing it only once."""
    name = str(path)
    try:
        # Decode the way Python does: honour a UTF-8 BOM or a coding declaration.
        with tokenize.open(path) as handle:
            source = handle.read()
    except (OSError, UnicodeError, SyntaxError, LookupError) as exc:
        return [Issue(name, 1, "CS000", f"could not read file: {exc}")]
    tree, issues = parse_source(name, source)  # issues holds CS000 if it does not parse
    for check in TEXT_CHECKS:
        issues.extend(check(name, source))
    if tree is not None:
        for ast_check in AST_CHECKS:
            issues.extend(ast_check(name, source, tree))
    noqa = noqa_lines(source)
    issues = [
        i for i in issues
        if i.line not in noqa or (noqa[i.line] and i.code not in noqa[i.line])
    ]
    return sorted(issues, key=lambda i: (i.path, i.line, i.code))


def scan(root: Path) -> list[Issue]:
    """Scan a file or directory and return all issues."""
    issues: list[Issue] = []
    for file in iter_python_files(root):
        issues.extend(scan_file(file))
    return issues
