# tagrule closeout

Written 2026-12-20 by an unattended run (branch `closeout`, cut from `main` at `2e2a46c`, the merge of PR #5). tagrule is a public Python command-line tool on synthetic data. **It is not deployed**, so this closeout has no live verification: there is no production route to check. Decisions for this closeout are D-078 to D-082 in `docs/tagrule/DECISIONS.md`.

## Built

Four phases, each merged into `main` in order: PR #1 kickoff, #2 Phase 1, #3 five-lens review fixes, #4 Phase 2, #5 Phase 3 (merged under D-077 for #2–#4; `git log --first-parent main`).

| Phase | What it added |
|---|---|
| 0 kickoff | PRD (checks T01–T11, normaliser N1–N4, matcher M1–M3, 63 worked examples derived by hand, TR-01–TR-13), decisions log, plan, `rules/taxonomy.yaml` v1, scaffold, CI |
| 1 | Pure checks: rules loader and hash, query parser, normaliser, OSA distance, matcher, campaign parser, `check_url`, share arithmetic; `check-url` and `rules-hash`; golden E-01–E-56 |
| review 2026-12-12 | Five fresh lens reviews: 8 MUST-FIX, all fixed (`docs/reviews/five-lens-2026-12-12.md`) |
| 2 | Link builder (`build`, `--fix`), seeded synthetic export generator, `audit` with `fixes.csv` and variant clusters, `eval`; golden E-57–E-63; pre-merge review fixes D-070–D-075 |
| 3 | `report.html` (stdlib, no scripts or links), `--suggest fake`, CLI polish, `tools/demo.sh`, `docs/DEMO.md`, committed example `docs/demo/` |
| closeout | This file, `docs/RELEASE_NOTES.md`, `docs/tagrule/BRIEF.md` and its screenshot, `docs/tagrule/LINKEDIN-DRAFTS.md`, a DEMO.md re-check, the cost review (D-080) |

## Verified, and how

All on 2026-12-20, in this run's cloud container, on `main` at `2e2a46c` before any closeout file was added. The PR body repeats the gate on the branch head.

| Check | Command | Result |
|---|---|---|
| Lock and install | `uv sync --locked` | exit 0 |
| Lint | `uv run ruff check .` | exit 0, `All checks passed!` |
| Format | `uv run ruff format --check .` | exit 0, `48 files already formatted` |
| Types | `uv run mypy` | exit 0, `Success: no issues found in 36 source files` |
| Tests | `uv run pytest` | exit 0, `366 passed` |
| Worked examples | `uv run tagrule eval` | exit 0, `63 cases / 63 match / 0 differ`; recall lines `k of k` for D1–D12, `clean: 150 of 150 rows with no finding` |
| Synthetic export | `uv run python tools/build_export.py --seed 20261212 --check` | exit 0, `2 of 2 files byte-identical (seed 20261212)` |
| Demo | `bash tools/demo.sh` | exit 0; both `cmp` checks against `docs/demo/` passed |
| DEMO.md vs demo output | a script compared each `- \`…\`` line in `docs/DEMO.md` with the demo output | 23 of 23 quoted lines found; no number drift. One wording fix to stop 7 and a "Last checked" line (D-079) |
| Report renders | Playwright Chromium (from the run environment, not a repository dependency), `docs/demo/report.html` at 1280×1400, device scale factor 2 | 1 request (the file itself); `scrollWidth` 1280; screenshot `docs/tagrule/brief/report-top.png` looked at |
| D-073 manifest check | `tagrule eval` in a temporary copy with `phase2.yaml` removed from `MANIFEST.json` | exit 2, `fixtures/golden: phase2.yaml not listed in MANIFEST.json` |
| D-070 formula cells | `tagrule audit` in a temporary directory on a one-row export with `utm_source==HYPERLINK(1)` | `fixes.csv` raw cell written as `'=HYPERLINK(1)` |
| Hosting and billing | `gh api` REST (D-080) | public repository, `has_pages` false, 0 deployments, 0 releases, 1 workflow (`ci`) |

The worked examples' expected values were derived by hand in the PRD and checked by fresh sub-agents three times (D-020; the 2026-12-12 review, 15 of 15; the 2026-12-15 review, 7 of 7 for E-57–E-63). "63 cases / 63 match" means the code reproduces those hand derivations. It does not mean the rules are right for any real team.

## Left open

Carried from `NEXT.md` (Phase 3 entry and the PR #4 review entry), with today's status. The run brief says not to fix these code nits, so none was touched.

| Item | Source | Status on 2026-12-20 |
|---|---|---|
| `base_url` not validated beyond B01 (a base `not a url`, or one with a newline or NUL, builds an OK link) | NEXT Phase 2, D-062, D-076 | **Open.** Needs a rule from Shane; D-076 recommends refusing control characters (exit 2). |
| A base ending in `&` with no `?` gets `?` appended (`…/p&?utm_…`); no row pins it | NEXT Phase 2, D-062 | **Open.** |
| `tagrule eval` accepting a shrunken manifest | NEXT Phase 2, D-062 | **Superseded by D-073**, verified today: a manifest missing a golden file exits 2. NEXT.md's Phase 3 entry still lists it. |
| CSV error line numbers point at the last line of a multi-line quoted record | NEXT Phase 2, D-062 | **Open.** |
| Spreadsheet formula injection in `fixes.csv` | NEXT Phase 2 and Phase 3 | **Superseded by D-070**, verified today: a raw `=…` cell is written with a leading `'`. NEXT.md's Phase 3 entry and README "Limits" still say it is not escaped (see "Copy for Shane" below). |
| If `report.html` cannot be written, `fixes.csv` may already be on disk (exit 2) | NEXT Phase 3, D-068 | **Open.** Each file is now written atomically (D-074), but the two writes are still separate. |
| A literal value `(absent)` and a missing value print the same in `fixes.csv` | D-076 | **Open.** |
| `build` echoes a `brief_id` with control characters to the terminal unescaped | D-076 | **Open.** |
| `audit --out ''` writes into the current directory | D-076 | **Open.** |
| Default `--rules` and `eval` paths are relative to the current directory (a hint is printed, D-062) | D-076, review L8 | **Open.** |
| PRD Q1–Q14 at their defaults (company name, vocab, share denominator, floor, tiers, `--fix` threshold, campaign pattern, licence, model, merge policy, `utm_term`, `video` medium, two headline shares, macro check) | PRD section 16 | **Open**, Shane's. Q10 was overridden by D-077 for PRs #2–#4 only. |
| `tools/demo.sh` stop 7 does not fail on drift: `cmp … && echo` is exempt from `set -e` and the script ends `exit 0`, so the CI step `bash tools/demo.sh` passes even if `docs/demo/` differs (pytest's `test_committed_example_report_regenerates_byte_for_byte` does fail) | Dec 24 review of PR #6, D-083 | **Open.** Code fix (e.g. `cmp … || exit 1`) left for a later PR; the closeout changes no code. |
| No LICENSE file (MIT intended, D-021) | PRD Q8 | **Open**, Shane's. |
| No accessibility scanner run; no test renders the report in a browser | NEXT Phase 3, D-068, D-069 | **Open.** Today's screenshot is a second look in headless Chromium, not a scan. |
| persona-lab formats never read by tagrule runs (D-004, D-038, D-054) | NEXT Phase 3 | **No longer blocking**: tagrule is finished. Today's run has persona-lab in scope for a separate job; tagrule's docs were not changed to match it. |
| Review L5, L7, L10–L12 (T02/T11 shared `detail`, malformed `%XX`, T08 wording, CLAUDE.md "pinned by a test" wording, export source note) | `docs/reviews/five-lens-2026-12-12.md` | **Not re-checked** in this run. |

## Not verified

- Anything about real analytics exports. Every number in the report, the demo and the brief comes from the synthetic export, whose defects were injected at chosen counts (PRD section 8, D-019). The recall `tagrule eval` prints shows the checks catch what the generator injects (D-051).
- The report in a screen reader, in any browser other than headless Chromium, or with an accessibility scanner.
- The GA4 statements in PRD section 1 and D-029 (from reviewer domain knowledge, not Google's documentation). Whether analytics tools keep leading or trailing whitespace, and which value they keep for a repeated param.
- "Tamsin Ridge Outfitters" and the product names `atlas`, `beacon`, `harbor` against real trademarks or companies (D-007). This run did not search them.
- Repository settings the cloud proxy would not read: GitHub Pages detail, environments, Actions secrets and variables, webhooks (all returned HTTP 403). See D-080.
- CI on the `closeout` branch head: see the PR.

## Copy for Shane (flagged, not edited)

The closeout skill says wording belongs to Shane, so these were flagged rather than rewritten:

1. `README.md` "Limits" says "`fixes.csv` writes raw values as they are: a raw value starting with `=` is not escaped for spreadsheet tools." Since D-070 this is false: such a cell gets a leading `'`.
2. `README.md` "At a glance" says every call is a row "(D-001–D-069)". The log now runs to D-082.
3. `NEXT.md`'s Phase 3 entry (still the top entry until this run) lists the formula-injection and shrunken-manifest items as open. Both are fixed. This run's NEXT.md entry says so; the old entry is history and is not edited.
4. PRD section 0's "Phase 1 (this kickoff's second PR) builds only…" sentence is history (D-066 says so).

## Cost

Nothing deployed, nothing billed that this run could find; D-080 has what was checked and what could not be read.
