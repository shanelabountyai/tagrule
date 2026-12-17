# tagrule

UTM and campaign-naming rules as data, a link builder that obeys them, and an audit that shows what a messy analytics export broke. A Python command-line tool. A build-log portfolio piece by Lab Intelligence.

> **Scope honesty.** Synthetic data only: "Tamsin Ridge Outfitters" and its products are invented and have not been checked against real companies. The taxonomy is an illustrative sample, not an industry standard. Confidence values are fixed tiers by method, not measured precision. Defect counts in the synthetic export (`fixtures/export.csv`) are chosen inputs (PRD section 8, D-019), not findings about real accounts; the recall that `tagrule eval` prints is measured on that synthetic export only. Ad-platform names such as `google` or `facebook` appear only as UTM vocabulary, not as data about those companies (D-027). No model call, no network, no connector. Not deployed.

## What it is

Campaign tagging is typed by many hands, so one source shows up as `Facebook`, `facebook`, `fb` and ` facebook`, and channel reports split. tagrule keeps the naming rules in one YAML file (`rules/taxonomy.yaml`) and does three things with them:

1. **Build.** `tagrule build` turns a campaign brief file into tagged URLs, or refuses each bad row with the check code that failed. `--fix` applies only the sure fixes (normalising and known aliases); a typo guess is never written into a link.
2. **Audit.** `tagrule audit` reads an analytics or landing-page export, runs eleven checks (T01–T11) on every tagged row, groups the violations, proposes a canonical value with a method and a fixed confidence tier, and works out the share of sessions affected. It writes `fixes.csv` (the working list, ranked by sessions) and `report.html` (a static page that explains it).
3. **Evaluate.** `tagrule eval` runs the 63 worked examples from the PRD and prints recall against the synthetic export's answer key.

## Who it is for

A marketing-ops analyst with a terminal, who wants a fix list ranked by sessions with a reason they can defend, and a campaign manager who wants bad links refused rather than silently "fixed". Also the hiring managers and prospects reading the build log, who want to see that the rules are data, the checks are exact, and every number can be traced to a command.

## At a glance

| | |
|---|---|
| **Who it is for** | A marketing-ops analyst (runs it), a campaign manager (receives links), a hiring manager or prospect (reads it). |
| **What was decided** | Rules are data in one YAML file. Eleven checks with exact definitions (PRD section 5). Proposals come from four fixed methods with fixed confidence tiers (100 / 95 / 80 / 60); ties are never broken. Shares are integer basis points over tagged sessions, floored. Every call is a row in `docs/tagrule/DECISIONS.md` (D-001–D-069). |
| **What was left out** | No live analytics or ad-platform connector, no writing fixes back anywhere, no hosting, no accounts, no real model: `--suggest fake` is a labelled fake for lines with no deterministic proposal (D-017, D-061). No learned or probabilistic matching (PRD section 14). |
| **The complete journey** | Edit `rules/taxonomy.yaml` → `tagrule build briefs.csv --out links.csv` → `tagrule audit export.csv --out out/` → open `out/report.html`, hand `out/fixes.csv` to whoever owns the ad accounts → `tagrule eval`. `bash tools/demo.sh` runs all of it on the synthetic data. |
| **Why someone comes back in week three** | New campaigns go live weekly and tagging drifts weekly. Re-running the audit on next week's export shows whether the share of affected sessions went down and which new raw values appeared; the rules file is the thing they keep editing. |
| **Design** | One static HTML file with inline CSS, no scripts and no links, with a print stylesheet; wide tables scroll inside their own region so the page fits a phone (see Limits for what was checked). Summary first, then the per-code table, the fix list ranked by sessions, variant clusters, the method legend and "Not verified". The CSV is the working artefact; the HTML is the explainer. |

## Quickstart

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/). Everything after `uv sync` runs offline.

```sh
git clone https://github.com/shanelabountyai/tagrule.git
cd tagrule
uv sync --locked
bash tools/demo.sh
```

The demo writes under `out/demo/` and ends with `out/demo/report.html`; `docs/DEMO.md` walks through its eight stops, each with the test that verifies it. On the synthetic export the audit prints `affected: 38969 of 69879 sessions (55.76%)` and `tagrule eval` prints `63 cases / 63 match / 0 differ`. A copy of the report is committed at `docs/demo/report.html`.

## Commands

Run from the repository root: `--rules` defaults to `rules/taxonomy.yaml` relative to the current directory (D-062).

```sh
uv run tagrule version
uv run tagrule rules-hash                                   # SHA-256 of the canonical rules
uv run tagrule check-url "URL"                              # exit 0 clean or untagged, 1 findings, 2 bad input
uv run tagrule build fixtures/briefs.csv --out links.csv    # exit 0 all OK, 1 any REFUSED, 2 bad input
uv run tagrule build fixtures/briefs.csv --out links.csv --fix   # applies only NORMALISE/ALIAS (>= 95)
uv run tagrule audit fixtures/export.csv --out out/         # writes out/fixes.csv and out/report.html; exit 0, 2 bad input
uv run tagrule audit fixtures/export.csv --out out/ --suggest fake   # adds the labelled fake-model column to the report
uv run tagrule eval                                         # 63 golden cases + recall per defect; exit 0, 1 differ, 2 bad input
uv run python tools/build_export.py --seed 20261212         # regenerate fixtures/export.csv and answer_key.csv
uv run python tools/build_export.py --seed 20261212 --check # exit 0 if the committed files are byte-identical
bash tools/demo.sh                                          # the whole journey, offline, into out/demo/
```

File contracts (PRD section 3): briefs are `brief_id,base_url,source,medium,date,region,product,objective,content,term`; `links.csv` is `brief_id,status,url,codes`; the export is `row_id,date,landing_page_url,sessions`; `fixes.csv` is `slot,field,raw,proposed,method,confidence,codes,rows,sessions`, sorted by sessions. `build` does not create its output directory; `audit` does.

## Reading the report

- **Headline.** Affected sessions over tagged sessions, floored to two decimals so it never overstates. Untagged sessions are on their own line and not in the share.
- **Findings by check code.** Rows and sessions per code. A row can carry several codes.
- **Fix list.** The top 50 `fixes.csv` lines. Each line is one slot, field and raw value with its proposal, method and confidence. A row can be in several lines, so line sessions do not add up to the headline. In raw values, `␠` marks a space.
- **Method and confidence.** EXACT and NORMALISE 100, ALIAS 95, EDIT 80 or 60, AMBIGUOUS, UNMAPPED and NONE 0. These are fixed labels attached to a method, not measured precision.
- **Fake suggestions.** With `--suggest fake`, AMBIGUOUS and UNMAPPED lines get a column labelled "fake model suggestion, not a real model". It is a fixed template; there is no real model in this repository, and `fixes.csv` is byte-identical with or without it.

## Limits

- Synthetic data only. The export's defects were injected at chosen counts (PRD section 8); the recall `tagrule eval` prints shows the checks catch what the generator injects, not how the tool performs on real exports (D-051).
- The taxonomy is an illustrative sample for an invented company. GA4 statements in the PRD come from reviewer domain knowledge, not from Google's documentation (PRD section 15).
- One headline share and one untagged line; `utm_term` is checked as a token; no named check for unresolved ad-platform macros. Each is an open question for Shane (PRD Q11–Q14).
- `fixes.csv` writes raw values as they are: a raw value starting with `=` is not escaped for spreadsheet tools.
- No accessibility scanner was run on the report, and no test renders it in a browser. It was built to the rules in D-060. During the Phase 3 run (2026-12-15) it was opened once in headless Chromium (Playwright from the run environment, not a repository dependency) at 1280 px and 390 px: no request other than the file itself, page width 390 px at 390 px, and the screenshots were looked at (D-068).
- Not deployed; no hosting, accounts, environment variables or secrets.

## Docs

- `docs/DEMO.md`: the eight demo stops, each verified by a test or command.
- `docs/tagrule/PRD.md`: rules, checks T01–T11, worked examples E-01–E-63, acceptance criteria TR-01–TR-13.
- `docs/tagrule/DECISIONS.md`: decision log; a row there outranks the PRD.
- `docs/tagrule/IMPLEMENTATION_PLAN.md`, `PHASE-1-PLAN.md`, `docs/tagrule/PHASE-2-PLAN.md`, `docs/tagrule/PHASE-3-PLAN.md`: phases and plans.
- `fixtures/README.md`: what each fixture is and where it came from.
- `NEXT.md`: where things stand.
