# NEXT

## 2026-12-12: Phase 1, pure rule checks (unattended run, branch `phase-1`)

**Built.** `rules.py` (typed loader, PRD 3.1 refusals, rules hash), `query.py` (Q1–Q5), `normalise.py` (N1–N4, charsets), `distance.py` (OSA), `match.py` (M1–M3, fixed tiers), `campaign.py` (P1–P5 and proposal), `checks.py` (`check_url`, T01–T11, slot order), `share.py` (floored basis points), CLI `rules-hash` and `check-url`. `fixtures/golden/examples.yaml` holds E-01–E-56 typed from the PRD; `tests/test_golden.py` pins all 56.

**Decided.** D-025 (v1 loader requires `-` and `_` separators), D-026 (empty optional param gives no finding).

**Left open.** Phase 2 (link builder, export generator, audit, fixes.csv, eval) not started; the run stops at the Phase 1 gate. PRD section 16 Q1–Q10 still at defaults. persona-lab's PRD/NEXT/README formats still unread (D-004).

**Gate (local, phase-1 head).** `uv sync --locked` exit 0 · `uv run ruff check .` "All checks passed!" · `uv run ruff format --check .` "26 files already formatted" · `uv run mypy` "Success: no issues found in 18 source files" · `uv run pytest` "92 passed". CI: see PR #2.

**You:** read PRD section 16 (Decisions for Shane), answer any you disagree with in a local session so it becomes a DECISIONS.md row, and pick the Phase 2 model (D-006 recommends Opus).

## 2026-12-12: kickoff (unattended run)

**Built.** `docs/tagrule/PRD.md` (checks T01–T11, normaliser N1–N4, matcher M1–M3, 63 worked examples derived by hand, acceptance TR-01–TR-13, 10 Decisions for Shane), `docs/tagrule/DECISIONS.md` (D-001–D-024), `docs/tagrule/IMPLEMENTATION_PLAN.md`, `PHASE-1-PLAN.md`, `CLAUDE.md`, README with scope-honesty block, `rules/taxonomy.yaml` v1, Phase 0 scaffold (pyproject + uv.lock with persona-lab pins, CI copied from persona-lab, `tagrule version`, one smoke test).

**Checked.** A fresh sub-agent that saw only the PRD recomputed all 63 examples: 62 matched; 3 must-fixes and 5 wording fixes applied (D-020).

**Decided.** D-001–D-024, all by the run with defaults; none by Shane yet.

**Left open.** PRD section 16, Q1–Q10. Persona-lab's PRD, NEXT.md and README could not be read (D-004).

**Gate (local, kickoff head).** `uv sync --locked` exit 0 · `uv run ruff check .` "All checks passed!" · `uv run ruff format --check .` exit 0 · `uv run mypy` "Success: no issues found in 3 source files" · `uv run pytest` "1 passed".

**You:** read PRD section 16 (Decisions for Shane) and answer any you disagree with in a local session; it records each as a new DECISIONS.md row.
