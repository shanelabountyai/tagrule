# NEXT

## 2026-12-12: five-lens review of PRs #1 and #2, fixes (unattended run, branch `fix/review-2026-12-12`)

**Built.** Five fresh lens reviews (correctness, tests, honesty, CLI/UX, marketing-ops fit) and a product-owner pass: `docs/reviews/five-lens-2026-12-12.md`. Fixes cut from `phase-1` (`127b24f`), draft PR into `phase-1`. Loader: bad YAML / non-UTF-8 / YAML tags exit 2 with one `error:` line, duplicate YAML keys refused, alias keys charset-checked, `params.required` fixed, strict `version`. Taxonomy: four GA4 params added to `params.optional` (rules hash now `f3cda8ed…495e`). CLI: empty URL exit 2, `raw=(absent)`, `detail=[…]`, confidence footer names the number. Tests: `tests/test_defects.py` (32 `check_url` cases over D1–D12 and every T-code, 3 untagged), more loader, CLI, field and property tests. Docs: PRD 0/1/3.1/4.4/5/5.1/15/16 and Appendix A (kickoff docs, fixed on this branch), README, `fixtures/README.md`.

**Checked.** 8 MUST-FIX found, all re-verified on `127b24f` and fixed. 15 worked examples re-derived by hand: 15 agree. Golden fixtures not edited; no test deleted, skipped or weakened.

**Decided.** D-027 to D-036 (run defaults; Shane can change any).

**Left open.** PRD Q11–Q14 (utm_term as free text, `video` medium and other taxonomy additions, two headline shares and click-ID split, macro check) — defaults unchanged (D-035). T02/T11 shared `detail`, duplicate T03 key findings, report accessibility spec: Phase 2–3. CLAUDE.md "pinned by a test" wording and PR #2 body wording not edited.

**Gate (local, fix branch).** `uv sync --locked` exit 0 · `uv run ruff check .` "All checks passed!" · `uv run ruff format --check .` "27 files already formatted" · `uv run mypy` "Success: no issues found in 19 source files" · `uv run pytest` "165 passed". CI: see the fix PR.

**You:** read PRD section 16 (Decisions for Shane, now Q1–Q14), answer any you disagree with in a local session so it becomes a DECISIONS.md row; then review the fix PR and fold it into `phase-1` yourself if you agree.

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
