# tagrule

UTM and campaign-taxonomy governor. Naming rules for UTM parameters and campaign names live in one YAML file; a link builder turns a campaign brief file into compliant tagged URLs; an audit reads an analytics/landing-page export, groups every violation, proposes a canonical value with a method and confidence, and estimates the share of sessions affected. Output: a static HTML report and a CSV of proposed fixes.

> **Scope honesty.** Synthetic data only: "Tamsin Ridge Outfitters" and its products are invented and have not been checked against real companies. The taxonomy is an illustrative sample, not an industry standard. Confidence values are fixed tiers by method, not measured precision. Defect counts in the synthetic export are chosen inputs, not findings about real accounts. No model call, no network, no connector. Not deployed.

## Status

Kickoff: PRD, decision log and Phase 0 scaffold. Phase 1 (pure rule checks, normaliser, golden fixtures) is on the `phase-1` branch. Link builder, audit and report come in Phases 2–3. See `NEXT.md`.

## Commands

```sh
uv sync --locked
uv run tagrule version
uv run tagrule rules-hash            # Phase 1
uv run tagrule check-url "URL"       # Phase 1
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

## Docs

- `docs/tagrule/PRD.md`: rules, checks T01–T11, worked examples E-01–E-63, acceptance criteria.
- `docs/tagrule/DECISIONS.md`: decision log; outranks the PRD.
- `docs/tagrule/IMPLEMENTATION_PLAN.md`, `PHASE-1-PLAN.md`: phases and the current plan.
