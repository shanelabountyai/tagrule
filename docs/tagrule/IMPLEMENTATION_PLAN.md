# tagrule implementation plan

Phases are stacked branches with draft PRs (D-001). Each phase stops at its gate: `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` (strict), `pytest`, all exit 0 locally and in CI.

| Phase | Branch | Builds | Acceptance | Exit |
|---|---|---|---|---|
| 0 | `kickoff` | PRD, kit (CLAUDE.md, NEXT.md, DECISIONS.md, this plan, PHASE-1-PLAN.md, README), pyproject + lock, CI, package skeleton with `tagrule version`, one smoke test | TR-08 (scaffold part) | Gate green; PRD examples rechecked by a fresh sub-agent (D-020) |
| 1 | `phase-1` | Rules loader + hash; query parser (Q1–Q5); normaliser (N1–N4); OSA distance; matcher (M1–M3); campaign parser + proposal (5.1); `check_url` (T01–T11); share arithmetic; `check-url` and `rules-hash` CLI; golden fixtures E-01–E-56 | TR-01–TR-08 | Gate green; every E-01–E-56 pinned by a test |
| 2 | `phase-2` | `fixtures/briefs.csv`; link builder (`build`, `--fix`); `tools/build_export.py --seed 20261212`; export loader; audit grouping, fixes.csv, variant clusters; `tagrule eval` recall vs answer key | TR-09–TR-11, E-57–E-63 | Gate green; fixtures regenerate byte-identically |
| 3 | `phase-3` | `report.html` (stdlib, D-018); `--suggest fake` with a fake model; CLI polish; demo script | TR-12, TR-13 | Gate green; report byte-identical across runs |

Model guidance (D-006, PRD Q9): Phase 1 and 2 on Opus; Phase 3 report layout could drop to Sonnet. Shane picks.

Out of scope in every phase: PRD section 14.
