# Auto-improve log

One entry per cycle: timestamp, change, PR link.

- 2026-11-30: initial scaffold (codescan CLI, 5 checks, tests).
- 2026-11-30 20:53 UTC: fixed the 2 self-scan CS004 issues (added docstrings) and added a test that keeps codescan self-clean. PR: https://github.com/sree1890/Improve-code-auto/pull/1
- 2026-11-30 22:52 UTC: added CS006 mutable-default-argument check with tests + README (branch auto-improve/2026-11-30-2252-mutable-default-args; PR link below in PR).
- 2026-12-01: added CS007 unused-import check (+tests, README). PR: (see branch auto-improve/2026-12-01-unused-imports)
- 2026-12-08: fixed crash on Python 3.9/3.10 when a file contains a null byte (ast.parse raises ValueError there); now reported as CS000 (+tests). Branch: auto-improve/2026-12-08-null-byte-crash
- 2026-12-08: added `# noqa` suppression and fixed CS007 false positive on quoted type hints (ideas from flake8/pyflakes behaviour).
- 2026-12-08: parse each file once instead of three times (shared tree for CS003-CS007); ~30% faster on a 589-file stdlib scan (on top of #4), identical output (+tests). Stacked on the null-byte branch. Branch: auto-improve/2026-12-08-parse-once
- 2026-12-08: fixed scanner skipping every file when the scan root's own path contains a folder named build/dist/venv/... (SKIP_DIRS now matched only below the root; +test). Branch: auto-improve/2026-12-08-skip-dirs-relative
- 2026-12-08: added CLI tests (tests/test_cli.py: exit codes 0/1/2, text and --json output, --version, default path, single file, python -m). Tests only. Branch: auto-improve/2026-12-08-cli-tests
