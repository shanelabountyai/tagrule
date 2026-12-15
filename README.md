# tagrule

UTM and campaign-taxonomy governor. Naming rules for UTM parameters and campaign names live in one YAML file; a link builder turns a campaign brief file into compliant tagged URLs; an audit reads an analytics/landing-page export, groups every violation, proposes a canonical value with a method and confidence, and estimates the share of sessions affected. Output today: a CSV of proposed fixes and a plain-text summary; a static HTML report is planned for Phase 3.

> **Scope honesty.** Synthetic data only: "Tamsin Ridge Outfitters" and its products are invented and have not been checked against real companies. The taxonomy is an illustrative sample, not an industry standard. Confidence values are fixed tiers by method, not measured precision. Defect counts in the synthetic export (`fixtures/export.csv`) are chosen inputs (PRD section 8, D-019), not findings about real accounts; the recall that `tagrule eval` prints is measured on that synthetic export only. Ad-platform names such as `google` or `facebook` appear only as UTM vocabulary, not as data about those companies (D-027). No model call, no network, no connector. Not deployed.

## Status

Phase 1 built (branch `phase-1`, plus review fixes on `fix/review-2026-12-12`): rules loader, query parser, normaliser, matcher, campaign checks, `check_url` T01–T11, share arithmetic and the `check-url` / `rules-hash` CLI, with E-01–E-56 pinned by tests. Phase 2 (branch `phase-2`, draft): link builder, seeded synthetic export, audit with `fixes.csv` and variant clusters, and `tagrule eval`, with E-57–E-63 pinned. The HTML report and `--suggest fake` are Phase 3 and not started. See `NEXT.md`.

## Commands

```sh
uv sync --locked
uv run tagrule version
uv run tagrule rules-hash                                   # SHA-256 of the canonical rules
uv run tagrule check-url "URL"                              # exit 0 clean or untagged, 1 findings, 2 bad input
uv run tagrule build fixtures/briefs.csv --out links.csv    # exit 0 all OK, 1 any REFUSED, 2 bad input
uv run tagrule build fixtures/briefs.csv --out links.csv --fix   # applies only NORMALISE/ALIAS (>= 95)
uv run python tools/build_export.py --seed 20261212         # regenerate fixtures/export.csv and answer_key.csv
uv run python tools/build_export.py --seed 20261212 --check # exit 0 if the committed files are byte-identical
uv run tagrule audit fixtures/export.csv --out out/         # writes out/fixes.csv, prints a summary; exit 0, 2 bad input
uv run tagrule eval                                         # 63 golden cases + recall per defect; exit 0, 1 differ, 2 bad input
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

All commands take `--rules PATH` (default `rules/taxonomy.yaml`, relative to the current directory). `links.csv` is `brief_id,status,url,codes`; `fixes.csv` is `slot,field,raw,proposed,method,confidence,codes,rows,sessions`, sorted by sessions. Confidence is a fixed tier by method (100/95/80/60), not measured precision. The recall printed by `tagrule eval` is measured on a synthetic export whose defects were injected to match these rules; it says the checks catch what the generator injects, not how the tool performs on real exports.

## Docs

- `docs/tagrule/PRD.md`: rules, checks T01–T11, worked examples E-01–E-63, acceptance criteria.
- `docs/tagrule/DECISIONS.md`: decision log; outranks the PRD.
- `docs/tagrule/IMPLEMENTATION_PLAN.md`, `PHASE-1-PLAN.md`, `docs/tagrule/PHASE-2-PLAN.md`: phases and plans.
