# tagrule release notes

## 0.1.0 (2026-12-20): closeout, not deployed

tagrule is a Python command-line tool that runs from a clone. **Nothing is deployed, hosted or published to a package index.** There is no server, no account, no environment variable and no secret. "Release" here means the code on `main` at `2e2a46c` (merge of PR #5, Phase 3) plus this closeout pack; the version string `tagrule version` prints is `0.1.0`. Synthetic data only: "Tamsin Ridge Outfitters" is invented and unverified (D-007).

### What is in it

- **Rules as data.** `rules/taxonomy.yaml` (v1, illustrative sample, D-008) and `tagrule rules-hash`, the SHA-256 of the canonical rules (`f3cda8ed…495e` for v1).
- **Eleven checks, T01–T11** (PRD section 5), one normaliser (N1–N4), and a matcher with four fixed methods and fixed confidence tiers 100 / 95 / 80 / 60. The tiers are labels, not measured precision (D-011). Ties are never broken (D-012).
- **`tagrule check-url`** checks one URL.
- **`tagrule build`** turns a brief file into tagged links, refusing a bad row with its check code. `--fix` applies only NORMALISE and ALIAS proposals (confidence ≥ 95); an EDIT guess is never written into a link (D-016).
- **`tagrule audit`** reads an export and writes `fixes.csv` (one line per slot, field and raw value, ranked by sessions) and `report.html` (one static file, no scripts and no links). The headline is affected sessions over tagged sessions, floored (D-013). `--suggest fake` adds a column from a fake model, labelled as fake, for lines with no deterministic proposal (D-017, D-061). No real model exists in the repository.
- **`tagrule eval`** runs the 63 worked examples from the PRD and prints recall against the synthetic export's answer key.
- **`tools/build_export.py --seed 20261212`** regenerates the 360-row synthetic export byte for byte. **`tools/demo.sh`** runs the whole journey offline (`docs/DEMO.md`).
- Hardening from the 2026-12-15 pre-merge review: spreadsheet formula cells in written CSVs get a leading `'` (D-070); `sessions` capped at 18 digits (D-071); an output that is an input file is refused (D-072); malformed manifests or golden cases exit 2 (D-073); atomic writes (D-074).

### Checked on 2026-12-20 (this closeout run, `closeout` branch cut from `main` at `2e2a46c`)

| Command | Exit | Printed |
|---|---|---|
| `uv sync --locked` | 0 | — |
| `uv run ruff check .` | 0 | `All checks passed!` |
| `uv run ruff format --check .` | 0 | `48 files already formatted` |
| `uv run mypy` | 0 | `Success: no issues found in 36 source files` |
| `uv run pytest` | 0 | `366 passed` |
| `uv run tagrule eval` | 0 | `63 cases / 63 match / 0 differ` |
| `uv run python tools/build_export.py --seed 20261212 --check` | 0 | `2 of 2 files byte-identical (seed 20261212)` |
| `bash tools/demo.sh` | 0 | both `cmp` checks against `docs/demo/` passed |

These were run before the closeout files were added; the PR body repeats the gate on the branch head. The closeout pack changes documentation and adds one image; it changes no code, rule, fixture or expected value.

### Not in it

No live analytics or ad-platform connector, no writing fixes back anywhere, no hosting, no accounts, no real model call, no learned matching (PRD section 14). No LICENSE file yet (D-021, PRD Q8). PRD questions Q1–Q14 are still at their defaults, except Q10 (merge policy), which D-077 overrode for PRs #2–#4.

### Known limits and open items

See `docs/tagrule/CLOSEOUT.md` ("Left open" and "Not verified"). In short: the D-076 rules (`base_url` validation and others) are Shane's to decide, and the Phase 2 review nits are recorded but not fixed.

### Closeout documents

- Exec brief draft: `docs/tagrule/BRIEF.md` (a file in the repository; not published as a document, per the run brief).
- LinkedIn drafts: `docs/tagrule/LINKEDIN-DRAFTS.md`, with 2 drafted posts and 2 unused angles. They are not in the Lab Intelligence Ledger; adding them is Shane's step.
- Cost review: D-080 in `docs/tagrule/DECISIONS.md`.
- Closeout record: `docs/tagrule/CLOSEOUT.md`.
