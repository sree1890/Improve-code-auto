# codescan

A small static code-quality scanner for Python. It is also the test subject for the
auto-improve loop: every 2 hours a scheduled run makes one small, tested improvement
and opens a pull request.

## Usage

```bash
python -m codescan path/to/project
python -m codescan path/to/project --json
```

Exit code is 1 when issues are found, 0 when clean.

Files are decoded as Python would: UTF-8 (with or without a BOM), or the encoding named
in a `# coding:` declaration.

## Checks

| Code  | Meaning                         |
|-------|---------------------------------|
| CS000 | Syntax or file read error       |
| CS001 | Line longer than 100 characters |
| CS002 | Trailing whitespace             |
| CS003 | Function longer than 50 lines   |
| CS004 | Public function without docstring |
| CS005 | Bare `except:`                  |
| CS006 | Mutable default argument (`[]`, `{}`, `set()`, ...) |
| CS007 | Imported name never used (skipped in `__init__.py`) |

To silence a warning, end the reported line with `# noqa` (all codes) or
`# noqa: CS001, CS007` (only those codes).

## Development

```bash
pip install -e .[dev]
pytest
```

## Auto-improve loop

Each run opens a pull request from a branch named `auto-improve/*`; nothing is merged
until a person reviews it. To stop the loop, create a file `.auto-improve/STOP` on the
default branch.
