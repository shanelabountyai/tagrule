# Phase 1 plan: pure rule checks, normaliser, golden fixtures

Branch `phase-1`, cut from `kickoff`. Draft PR #2 into `kickoff`. Scope is D-023; nothing here reads a file other than `rules/taxonomy.yaml` and `fixtures/golden/examples.yaml`, and nothing writes.

## Tasks (in order, test first)

1. **Golden fixtures.** `fixtures/golden/examples.yaml` holds E-01–E-56 exactly as in PRD section 12; `fixtures/README.md` says where each value came from (hand derivation, rechecked by D-020) and that values are never edited to pass a test.
2. **Rules** (`src/tagrule/rules.py`). Pydantic model of `taxonomy.yaml`; loader refusals from PRD 3.1 (alias target not in vocab, alias equal to a vocab entry, duplicate entry, vocab entry failing its charset, pair naming an unknown source or medium, separator not 1 char); `rules_hash()` = SHA-256 of canonical JSON. TR-01.
3. **Query parser** (`query.py`): Q1–Q5, returning ordered `(raw_key, identity, value)` triples.
4. **Normaliser** (`normalise.py`): N1–N4; charset regexes; hypothesis idempotence property. TR-02.
5. **Distance** (`distance.py`): OSA with direct tests (identity 0, transposition 1, empty strings, symmetry property).
6. **Matcher** (`match.py`): M1–M3 and the key variant (M3 on identity, no normaliser). TR-03.
7. **Campaign** (`campaign.py`): P1–P5 reasons and the proposal rule. TR-04.
8. **Checks** (`checks.py`): `check_url` → `Untagged` or ordered findings with codes T01–T11. TR-05.
9. **Share** (`share.py`): `share_bps`, `format_share`. TR-06.
10. **CLI**: `tagrule rules-hash`, `tagrule check-url URL` (exit 0 clean or untagged, 1 findings, 2 bad rules). TR-07.
11. NEXT.md entry, PR #2 body, gate output.

## Gate

`uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest`: all exit 0 locally and in CI on `phase-1`. Stop there; Phase 2 does not start in this run.
