"""Walk a directory and run all checks over Python files."""

from pathlib import Path

from .checks import ALL_CHECKS, Issue

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist"}


def iter_python_files(root: Path):
    """Yield .py files under root, skipping common non-source directories."""
    if root.is_file():
        if root.suffix == ".py":
            yield root
        return
    for path in sorted(root.rglob("*.py")):
        if not SKIP_DIRS.intersection(path.parts):
            yield path


def scan_file(path: Path) -> list[Issue]:
    """Run every check on a single file."""
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [Issue(str(path), 1, "CS000", f"could not read file: {exc}")]
    issues: list[Issue] = []
    for check in ALL_CHECKS:
        issues.extend(check(str(path), source))
    return sorted(issues, key=lambda i: (i.path, i.line, i.code))


def scan(root: Path) -> list[Issue]:
    """Scan a file or directory and return all issues."""
    issues: list[Issue] = []
    for file in iter_python_files(root):
        issues.extend(scan_file(file))
    return issues
