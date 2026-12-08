"""Command-line entry point: python -m codescan <path>."""

import argparse
import json
from dataclasses import asdict
import sys
from pathlib import Path

from . import __version__
from .scanner import scan


def main(argv=None) -> int:
    """Run the scanner. Exit code 1 if any issues were found."""
    parser = argparse.ArgumentParser(prog="codescan", description="Python code-quality scanner")
    parser.add_argument("path", nargs="?", default=".", help="file or directory to scan")
    parser.add_argument("--json", action="store_true", help="output issues as JSON")
    parser.add_argument("--version", action="version", version=f"codescan {__version__}")
    args = parser.parse_args(argv)

    root = Path(args.path)
    if not root.exists():
        print(f"error: {root} does not exist", file=sys.stderr)
        return 2

    issues = scan(root)
    if args.json:
        print(json.dumps([asdict(i) for i in issues], indent=2))
    else:
        for issue in issues:
            print(issue)
        print(f"\n{len(issues)} issue(s) found")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
