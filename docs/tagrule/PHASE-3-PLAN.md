# Phase 3 plan: static report, `--suggest fake`, CLI polish, demo

Branch `phase-3`, cut from `phase-2` at `1ffbc71` (D-053). Draft PR into `phase-2`. Scope: IMPLEMENTATION_PLAN Phase 3 (`report.html` with the stdlib (D-018), `--suggest fake` with a fake model (D-017), CLI polish, demo script), PRD sections 3.7, 9 and 10, acceptance TR-12 and TR-13. Phase 3 is the last phase in the plan, so this phase also writes the final README and `docs/DEMO.md` and proves a clean clone runs the demo offline. Synthetic data only. No network, no model, no new dependency (D-065).

## At a glance

| | |
|---|---|
| **Who it is for** | Same as the PRD: a marketing-ops analyst with a terminal, and the hiring managers and prospects reading the build log. |
| **What is decided** | D-053–D-067 below (D-067: CI runs `bash tools/demo.sh`). PRD Q1–Q14 keep their defaults. No earlier golden case, check or pinned output changes. |
| **What is left out** | Any live model, network call or API key (the only suggestion model is the fake). Hosting the report. Interactive features: the report has no scripts. The Phase 2 review nits (D-062 says which stay open). |
| **The journey after this phase** | `tagrule build fixtures/briefs.csv --out links.csv` → `tagrule audit fixtures/export.csv --out out/ --suggest fake` → open `out/report.html`, hand `out/fixes.csv` to whoever owns the ad accounts → `tagrule eval`. `bash tools/demo.sh` runs all of it. |
| **Week three** | Re-run `audit` on next week's export: the headline line, per-code table and clusters in `report.html` show whether the share of affected sessions went down and which new raw values appeared. |
| **Design** | One static HTML file: inline CSS only, no scripts, no links, readable printed. Summary first, then the per-code table, the fix list ranked by sessions, the variant clusters, the method legend and "Not verified". Every number is computed from the input files. |

## Pieces, in commit order (failing tests first, then code)

| # | Piece | Files | Pins |
|---|---|---|---|
| 0 | Plan and D-rows | this file, `DECISIONS.md` | — |
| 1 | Report renderer: PRD 9 items 1–7 from an `AuditResult`, stdlib `html` escaping, raw whitespace made visible, top 50 fix lines, no network references | `src/tagrule/report.py`, `tests/test_report.py` | The hand-derived 6-row export of `tests/test_audit.py` (`500 of 900 sessions (55.55%)`, 4 of 5 rows, 300 untagged, three fix lines); byte-identical across runs; 7 section headings in order; "Not verified" equals PRD 15 |
| 2 | Fake suggestion model and `--suggest fake` | `src/tagrule/suggest.py`, `report.py`, `tests/test_suggest.py` | Only AMBIGUOUS/UNMAPPED groups get a suggestion, each labelled "fake model suggestion, not a real model"; `fixes.csv` bytes are identical with and without the flag; no environment variable or socket is touched |
| 3 | CLI polish: `audit` writes `report.html` and takes `--suggest fake`; an unknown `--suggest` value exits 2; a missing default rules file says how to fix it | `src/tagrule/cli.py`, `tests/test_cli.py`, `tests/test_report.py` | Exit codes of PRD 10 unchanged |
| 4 | Committed example report: `docs/demo/report.html` and `docs/demo/fixes.csv` from the synthetic export, with a test that regenerates them byte for byte | `docs/demo/`, `tests/test_report.py` | TR-12 byte-identical; every number in it comes from `tagrule audit fixtures/export.csv --out docs/demo --suggest fake` |
| 5 | Demo script and `docs/DEMO.md` (numbered stops, each "verified by" a test or command) | `tools/demo.sh`, `docs/DEMO.md`, `tests/test_demo.py` | Every number quoted in DEMO.md appears in the output of the command it names (a test checks it) |
| 6 | README (what it is, who it is for, At a glance, quickstart, limits), `fixtures/README.md`, NEXT.md, PR | docs | — |

## Worked examples and acceptance items

PRD section 12 has no Phase 3 examples (E-01–E-63 are Phases 1–2, all unchanged). Phase 3 is pinned by:

| Item | Evidence planned |
|---|---|
| TR-12 `report.html` contains every section in 9 | `tests/test_report.py`: headings 1–7 in order; headline, rows and untagged lines of the 6-row export; per-code table with 11 codes; fix lines; clusters (E-57 spellings); legend with all 7 methods; "Not verified" text equal to PRD 15; synthetic-data notice |
| TR-12 no network references | `tests/test_report.py`: no `<script`, `<link`, `<img`, `<iframe`, `src=`, `href=`, `url(`, `@import` in the file; a raw value `<script>…` or `https://…` in the export is escaped text, not markup |
| TR-12 byte-identical across runs | Two runs, different output directories and different spellings of the export path → equal bytes; `docs/demo/report.html` regenerates byte for byte |
| TR-13 only the fake model | `suggest.py` imports no `os`, `socket`, `urllib`, `http`, `subprocess`; a test runs `audit --suggest fake` with `socket.socket` and `os.environ` access patched to fail |
| TR-13 no API key read | The same test: `os.environ`/`os.getenv` are patched to raise and the run still exits 0 |
| TR-13 deterministic proposals unchanged | `fixes.csv` bytes equal with and without `--suggest fake`; the report's proposal columns are equal too |

## Exit criteria (all needed before the phase-3 PR leaves draft review)

1. `tagrule audit EXPORT --out DIR` writes `DIR/report.html` with every PRD 9 section; no network references; byte-identical across runs (TR-12).
2. `--suggest fake` adds a labelled column for AMBIGUOUS/UNMAPPED groups only, from the fake model only; no API key or environment variable read; `fixes.csv` and the deterministic proposals unchanged (TR-13).
3. `docs/demo/report.html` and `docs/demo/fixes.csv` regenerate byte for byte from the synthetic export (a test).
4. `bash tools/demo.sh` runs offline from a clean clone after `uv sync --locked`, and `docs/DEMO.md` has numbered stops, each verified by a test or command; every number in DEMO.md and the README appears in the output of a command a reader can run.
5. README rewritten as the finished tool (what it is, who it is for, At a glance, quickstart, limits) with the scope-honesty block kept.
6. Gate: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest`, `uv run tagrule eval`, `uv run python tools/build_export.py --seed 20261212 --check`, all exit 0 locally and in CI; E-01–E-63 still 63 of 63.
7. A fresh agent that has not seen this run's reasoning reviews the diff and docs against the PRD, this plan and CLAUDE.md; MUST-FIXes fixed with tests.

## Commands

```sh
uv run tagrule audit fixtures/export.csv --out out/ [--suggest fake]   # writes out/fixes.csv and out/report.html; exit 0, 2 bad input
bash tools/demo.sh                                                      # the whole journey, offline; output under out/demo/
uv run tagrule audit fixtures/export.csv --out docs/demo --suggest fake # regenerates the committed example report
```

## Open questions (defaults in force; each has a D-row)

| # | Question | Default |
|---|---|---|
| P3-1 | Separate `report` command, or does `audit` write it? | `audit` writes `report.html` next to `fixes.csv` (PRD 3.7) (D-055). |
| P3-2 | How does the report name its input without breaking byte-identity? | File name only plus the SHA-256 of its bytes; no directory, no timestamp (D-056). |
| P3-3 | How are raw values with spaces shown? | Escaped, in `<code>`, with space, tab, CR and LF drawn as `␠ ␉ ␍ ␊`; `fixes.csv` keeps the exact bytes (D-057). |
| P3-4 | Where does the fake suggestion appear? | An extra fix-list column in `report.html` only; `fixes.csv` keeps its PRD 3.5 header (D-061). |
| P3-5 | Does the fake model read a canned-response fixture? | No: it is a fixed template filled from the group and the rules (D-061). |
| P3-6 | Which CLI polish? | The three items in D-062; the default `--rules` path stays relative to the current directory. |
| P3-7 | Commit an example report? | Yes, `docs/demo/`, regenerated byte for byte by a test (D-063). |
