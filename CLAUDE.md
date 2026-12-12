# tagrule: rules for Claude Code

tagrule is a deterministic Python CLI that keeps UTM and campaign-naming rules as data, builds compliant tagged links from a campaign brief file, and audits a messy analytics/landing-page export: it groups violations, proposes canonical values with a method and confidence, and estimates the share of sessions affected. Output is a static HTML report plus a CSV of proposed fixes. It is a portfolio piece for Shane's build log; audience is marketing-ops hiring managers and Lab Intelligence prospects.

## Read these before doing anything
1. `NEXT.md`: session state; the top entry is the latest run.
2. `docs/tagrule/DECISIONS.md`: D-001 onward. **A row there outranks the PRD.**
3. `docs/tagrule/PRD.md`: acceptance criteria TR-01 to TR-13, worked examples E-01 to E-63 (section 12), Decisions for Shane (section 16).
4. `docs/tagrule/IMPLEMENTATION_PLAN.md` and the current `PHASE-N-PLAN.md`.
5. `fixtures/README.md` (from Phase 1).

## Honesty rules (never break these)
- **Synthetic data only.** "Tamsin Ridge Outfitters" and its products are invented and unverified (D-007). URLs use `example.com`. No real company names in fixtures.
- **No network, ever.** The tool makes no live calls. The AI suggestion step is a flag that only uses a fake model (D-017). No API key, no `.env`.
- **Not deployed.** No hosting, no env vars, no secrets.
- **No invented numbers.** No statistic, benchmark or "typical defect rate" in the docs, report or PRs. Every number in the PRD's worked examples is derived by hand and pinned by a test. Synthetic defect counts are inputs and are labelled as such.
- **Confidence tiers are labels, not measured precision** (D-011). Say so wherever they are shown.
- Never name PMI. Never use the "26 to 3" figure.
- Report what happened. "Not verified" is a normal PR section.

## Engineering rules
- Python 3.12, `src/` layout, uv, pydantic v2, typer, pyyaml, pytest, hypothesis, ruff, mypy `--strict`. Pins live in `pyproject.toml`, copied from persona-lab (D-005). A pin change or new dependency needs a DECISIONS.md row.
- **Integers only** for counts, shares (basis points, floored) and confidences.
- **Deterministic.** No randomness, clock or environment variable in `src/`. The only randomness is the seeded generator in `tools/` (Phase 2). Same inputs → byte-identical outputs.
- **Rules are data** in `rules/taxonomy.yaml`. Code never hard-codes a vocabulary value.
- **Ties stay ties** (D-012): two equally close vocab entries give AMBIGUOUS, never a pick.
- **PRD section 12 is a contract.** Tests read `fixtures/golden/examples.yaml`. Never edit an expected value to make a test pass; if code and PRD disagree, stop and show both derivations.
- **Gates before any PR update:** `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest`. Never loosen a gate; never delete, skip or weaken a test.

## Working rules
- Draft PRs only; never merge (D-001). One branch per step, stacked: `kickoff`→`main`, `phase-1`→`kickoff`, `phase-N`→`phase-N-1`. Never push `main`. Never force-push.
- When a decision is needed: ask if Shane is present; otherwise add the next numbered DECISIONS.md row and continue. Rows are never edited or deleted.
- Stay inside the current phase. Stop at the phase gate.
- Small commits that name their files (never `git add -A`).
- Update `NEXT.md` at the end of every run: built, decided, left open, gate output, and hand steps starting "You:".

## Cross-repo rules
- No connectors: never call Notion, Stripe, Postman, Gmail, HubSpot, Vercel, Drive or Zapier. `gh` (REST) is the only outside service.
- LLM steps use a fake model.
- An "At a glance" block (who it is for, what was decided and left out, the journey, why return in week three, design) leads every brief and PR.
