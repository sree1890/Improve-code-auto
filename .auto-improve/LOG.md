# Auto-improve log

One entry per cycle: timestamp, change, PR link.

- 2026-11-30: initial scaffold (codescan CLI, 5 checks, tests).
- 2026-11-30 20:53 UTC: fixed the 2 self-scan CS004 issues (added docstrings) and added a test that keeps codescan self-clean. PR: https://github.com/sree1890/Improve-code-auto/pull/1
- 2026-11-30 22:52 UTC: added CS006 mutable-default-argument check with tests + README. PR: https://github.com/sree1890/Improve-code-auto/pull/2
- 2026-12-01: added CS007 unused-import check (+tests, README). PR: https://github.com/sree1890/Improve-code-auto/pull/3
- 2026-12-08: fixed crash on Python 3.9/3.10 when a file contains a null byte (ast.parse raises ValueError there); now reported as CS000 (+tests). PR: https://github.com/sree1890/Improve-code-auto/pull/6
- 2026-12-08: added `# noqa` suppression and fixed CS007 false positive on quoted type hints (ideas from flake8/pyflakes behaviour). PR: https://github.com/sree1890/Improve-code-auto/pull/4
- 2026-12-08: parse each file once instead of three times (shared tree for CS003-CS007); ~30% faster on a 589-file stdlib scan (on top of #4), identical output (+tests). PR: https://github.com/sree1890/Improve-code-auto/pull/8
- 2026-12-08: fixed scanner skipping every file when the scan root's own path contains a folder named build/dist/venv/... (SKIP_DIRS now matched only below the root; +test). PR: https://github.com/sree1890/Improve-code-auto/pull/5
- 2026-12-08: added CLI tests (tests/test_cli.py: exit codes 0/1/2, text and --json output, --version, default path, single file, python -m). Tests only. PR: https://github.com/sree1890/Improve-code-auto/pull/7
- 2026-12-08: readability pass (docstrings, accurate checks.py module docs, asdict in CLI, README wording, PR links in this log). No behaviour change. PR: https://github.com/sree1890/Improve-code-auto/pull/9
- 2026-12-08 18:52 UTC: fixed one too deeply nested file crashing the whole scan (RecursionError/MemoryError now CS000; +tests, README). PR: https://github.com/sree1890/Improve-code-auto/pull/12
