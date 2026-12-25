# NEXT

## 2026-12-24: independent review of PR #6 (unattended run, branch `closeout`)

**Built.** A fresh reviewer read the diff, the PR body and CLAUDE.md. Fixed on this branch in 3 docs-only commits (`5ee5bb6`, `fe36bb5`, `85dd22e`): DEMO.md stop 7 no longer says `demo.sh` exits non-zero on a `cmp` difference (it exits 0; `cmp … && echo` is exempt from `set -e`); BRIEF and LinkedIn draft wording (no "eight rows in the report", which no command printed; the guess is shown by `check-url` and `audit`, while `build` only refuses; no job title; the dedupe section is cut to 1 line with no private Ledger detail; "made-up retailer"); RELEASE_NOTES and CLOSEOUT note that D-077 overrode Q10 for PRs #2–#4. No code, test, fixture or golden value changed.

**Decided.** D-083 (fix wording only; leave rows D-078 and D-081 as written).

**Left open.** `tools/demo.sh` does not fail on drift in `docs/demo/`, so the CI step `bash tools/demo.sh` cannot catch it (pytest does); it is in the CLOSEOUT "Left open" table and needs a later code PR. Optional trims to D-078 ("about 22 seconds", unsourced) and D-081 (career-numbers wording, Ledger size), which are Shane's to make before merge. "I built" in the drafts. Everything in the 2026-12-20 entry below is still open.

**Gate (local, branch head after the fixes).** `uv sync --locked` 0 · `uv run ruff check .` "All checks passed!" · `uv run ruff format --check .` "52 files already formatted" · `uv run mypy` "Success: no issues found in 36 source files" · `uv run pytest` "366 passed". CI: see the PR comment.

**You:** read the Dec 24 review comment on PR #6. If you accept the wording, mark the PR ready and merge it (D-001 keeps Claude and the merge loop from merging it). Optionally trim D-078 and D-081 first. Pick a LinkedIn draft, if any.

## 2026-12-20: closeout pack (unattended run, branch `closeout`)

**Closure status.** tagrule is finished and **not deployed**. Closeout items done on 2026-12-20: (a) `docs/DEMO.md` re-checked against a fresh `bash tools/demo.sh`, 23 of 23 quoted lines found, two wording fixes (D-079); (b) `docs/RELEASE_NOTES.md`; (c) `docs/tagrule/CLOSEOUT.md` (built, verified how, left open, not verified, copy for Shane); (d) cost review D-080: nothing deployed or billed found, 5 settings endpoints unreadable (403); (e) `docs/tagrule/BRIEF.md` with `docs/tagrule/brief/report-top.png`; (f) `docs/tagrule/LINKEDIN-DRAFTS.md`, 2 drafts and 2 unused angles. No code, rule, fixture, golden case or expected value changed. Cut from `main` at `2e2a46c`.

**Decided.** D-078 (not-deployed closeout; model: configured `claude-opus-5-5`, runtime reported Opus 5.5), D-079 (DEMO.md), D-080 (cost), D-081 (LinkedIn drafts stay in the repo; Ledger read only), D-082 (brief and screenshot).

**Left open.** D-076 rules (`base_url` validation first); Phase 2 nits: `&`-ended base, multi-line CSV line numbers; `report.html` failing after `fixes.csv` is written; PRD Q1–Q14; LICENSE (D-021); no accessibility scan. Two items the Phase 3 entry below lists as open are **fixed and re-verified today**: formula cells (D-070, `'=HYPERLINK(1)` written) and the shrunken manifest (D-073, exit 2). Full table in `CLOSEOUT.md`.

**Gate (local, `main` at `2e2a46c`, before closeout files).** `uv sync --locked` 0 · `uv run ruff check .` 0 "All checks passed!" · `uv run ruff format --check .` 0 "48 files already formatted" · `uv run mypy` 0 "Success: no issues found in 36 source files" · `uv run pytest` 0 "366 passed" · `uv run tagrule eval` 0 "63 cases / 63 match / 0 differ" · `uv run python tools/build_export.py --seed 20261212 --check` 0 "2 of 2 files byte-identical (seed 20261212)" · `bash tools/demo.sh` 0. Branch head: see the PR body. CI: see the PR.

**Not verified.** Real exports; the report in a screen reader or a non-Chromium browser; Pages, environments, secrets, variables and webhooks (403 from the cloud proxy); the invented names against real trademarks.

**You:** review the draft PR "tagrule closeout pack" (left as a draft on purpose: it adds a screenshot and is the first closeout here). Pick which LinkedIn draft, if any, goes into the Ledger (read draft B beside Ledger post #160 first). Fix the two README lines flagged in `CLOSEOUT.md` "Copy for Shane". In repository settings, confirm there are no secrets, variables, environments or webhooks (D-080). Decide D-076 and confirm the licence.

## 2026-12-15: Phase 3, static report, `--suggest fake`, CLI polish, demo (unattended run, branch `phase-3`)

**Built.** Cut from `phase-2` at `1ffbc71` (D-053; PR #4 still open). `src/tagrule/report.py`: `report.html` with PRD 9 sections 1–7, stdlib only, escaped raw values with whitespace drawn, top 50 fix lines, no scripts or links (D-055–D-060). `src/tagrule/suggest.py`: `SuggestionModel` protocol, one implementation `FakeModel` (a fixed template), a labelled column for AMBIGUOUS/UNMAPPED lines only (D-061). CLI: `audit` writes `report.html` beside `fixes.csv` and takes `--suggest fake` (anything else exits 2); a missing default rules file says to run from the repository root (D-062). `docs/demo/report.html` and `docs/demo/fixes.csv` regenerate byte for byte (D-063). `tools/demo.sh` (8 stops, `uv run --locked --offline`), `docs/DEMO.md` with a "Verified by" line per stop, `fixtures/demo_briefs.csv` (E-58, E-61–E-63), CI step `bash tools/demo.sh` (D-064, D-067). README rewritten as the finished tool (D-066). No new dependency (D-065).

**Exit criteria (PHASE-3-PLAN).**
1. `report.html` with every PRD 9 section, no network references, byte-identical across runs, output directories and path spellings (TR-12): `tests/test_report.py`, `tests/test_cli_report.py`. Met.
2. `--suggest fake`: fake model only, labelled, AMBIGUOUS/UNMAPPED only, `fixes.csv` byte-identical with and without it, no environment read or socket (TR-13): `tests/test_suggest.py`, `tests/test_cli_report.py`. Met.
3. `docs/demo/` regenerates byte for byte: `test_committed_example_report_regenerates_byte_for_byte`. Met.
4. Demo offline from a clean clone: `git clone` of the branch into a temp directory, `uv sync --locked` (exit 0), then `unshare -n bash -c '…; bash tools/demo.sh'`: a network probe in the same namespace failed (curl exit 6) and the demo exited 0, with both `cmp` checks against `docs/demo/` passing and the clone's tree left clean. `tests/test_demo.py` runs every DEMO.md stop and checks every quoted line and exit code. Met.
5. README with At a glance, quickstart, limits; scope-honesty block unchanged. Met.
6. Gate green locally (below). CI: see the PR.
7. A fresh reviewer: 1 MUST-FIX, 4 SHOULD-FIX, 5 NIT; all fixed or recorded (D-068, D-069).

**Decided.** D-053–D-069 (run defaults; Shane can change any). PRD Q1–Q14 unchanged.

**Left open.** Phase 2 nits (D-062): unvalidated `base_url`, a base ending in `&` with no `?`, eval accepting a shrunken manifest, CSV line numbers for multi-line records. Spreadsheet formula injection in `fixes.csv`. If `report.html` cannot be written, `fixes.csv` may already be on disk (exit 2). No accessibility scanner run and no test renders the report in a browser; it was looked at once with headless Chromium at 1280 and 390 px (D-068). persona-lab still unreadable (D-054).

**Gate (local).** Base `1ffbc71`: sync 0 · ruff 0 "All checks passed!" · format 0 "39 files already formatted" · mypy 0 "29 source files" · pytest 0 "248 passed" · eval 0 "63 cases / 63 match / 0 differ" · fixtures `--check` 0 "2 of 2 files byte-identical". Head: see the PR body "Gate results" (same commands plus `bash tools/demo.sh`).

**Not verified.** Anything about real exports; the report in a screen reader or any browser other than headless Chromium; persona-lab's formats.

**You:** review PR #2, then #3, then #4, then the Phase 3 PR, in that order. Open `docs/demo/report.html` in your browser and read it once as a hiring manager would. Answer any PRD Q1–Q14 you disagree with in a local session. The 7:30 PM CT run of this task will find the open phase-3 PR and stop; that is expected.
## 2026-12-15: independent pre-merge review of PR #4 and fixes (unattended run, branch `phase-2`)

**Checked.** Four fresh agents reviewed `24fa950..1ffbc71` with no view of each other's reasoning: (1) PRD-only recomputation of E-57–E-63 plus 7 section-7 edge cases; (2) correctness and edge cases; (3) robustness and output paths; (4) Phase 1 integrity, 51 code mutations, honesty. Worked examples: 7 of 7 match (PRD, golden and tool); edge cases 7 of 7. Phase 1 golden files, `tests/test_golden.py` and the rules file are unchanged; no test deleted, skipped or weakened. Every number quoted in the Phase 2 entry below re-ran as printed.

**Fixed** (failing tests first, `tests/test_review_2026_12_15.py`): MUST-FIX formula injection in `fixes.csv`/`links.csv` (D-070); `sessions` over 4300 digits crashed `audit` (D-071); `build`/`audit` could overwrite their own input or rules file (D-072); malformed manifest or golden case gave a traceback and exit 1 (D-073). SHOULD-FIX: empty or partial manifest passed (D-073); non-atomic writes and generator tracebacks (D-074); 10 coverage tests for mutations that survived (fixes.csv tie-break, codes union, cluster validity and first occurrence, T02 table, recall per defect and per brief, clean count, too many fields). D-075 corrects D-040/D-049 wording. D-070 starts after `phase-3`'s D-053–D-069 so numbers stay unique.

**Left open.** D-076: `base_url` validation (control characters), `(absent)` ambiguity, terminal echo of `brief_id`, `audit --out ''`, cwd-relative defaults. PR #5 (`phase-3`) will conflict in `src/tagrule/cli.py` (`audit` command) and `docs/tagrule/DECISIONS.md`/`NEXT.md` when it is updated onto this branch; its `report.html` write should get the D-072 same-file check and the D-074 atomic write.

**Gate (local, phase-2 after fixes).** `uv sync --locked` 0 · `uv run ruff check .` 0 "All checks passed!" · `uv run ruff format --check .` 0 "40 files already formatted" · `uv run mypy` 0 "Success: no issues found in 30 source files" · `uv run pytest` 0 "307 passed" · `uv run tagrule eval` 0 "63 cases / 63 match / 0 differ" · `uv run python tools/build_export.py --seed 20261212 --check` 0 "2 of 2 files byte-identical (seed 20261212)". CI: see the PR.

**You:** merge in order #2, #3, #4, then bring #5 up to date with `phase-2` (resolve `cli.py` audit block and the DECISIONS/NEXT tops) before reviewing it. Decide D-076's `base_url` rule.

## 2026-12-15: Phase 2, link builder, export, audit, eval (unattended run, branch `phase-2`)

**Built.** Cut from `fix/review-2026-12-12` at `24fa950` (PRs #2 and #3 still open, D-037). `tagrule build` (PRD 7: checks shared with `check_url`, `--fix` ≥ 95 only, B01, URL assembly, `links.csv`); `fixtures/briefs.csv` (24 hand-written briefs, D-040) and `tools/build_export.py --seed 20261212` (PRD 8, D-041) writing `fixtures/export.csv` (360 rows) and `fixtures/answer_key.csv`; `tagrule audit` (export contract, headline share, per-code table, `fixes.csv`, variant clusters); `tagrule eval` (manifest check, 63 golden cases, recall per defect type). `fixtures/golden/phase2.yaml` (E-57–E-63) and `MANIFEST.json` were committed before any Phase 2 code (D-039). CI gains `tagrule eval` and the fixtures `--check` step. No new dependency (D-048).

**Exit criteria.**
1. E-57–E-63 pinned (`tests/test_build.py`, `tests/test_audit.py`, `tagrule eval`); `examples.yaml` and `tests/test_golden.py` untouched. Met.
2. `build_export.py --seed 20261212 --check` → "2 of 2 files byte-identical"; `tests/test_export.py` pins the PRD 8 counts and that each injected row carries exactly its expected codes. Met.
3. `tagrule eval` → "63 cases / 63 match / 0 differ"; recall D1–D12 each n of n, clean 150 of 150. This is measured on synthetic rows injected to fit these rules, so it is not evidence about real exports (D-051). Met.
4. README documents `build`, `audit`, `eval`, the generator, and exit codes. Met.
5. Gate green locally (below). CI: see the PR.
6. A fresh reviewer re-derived E-57–E-63 from the PRD alone (7 of 7 agree) and a 6-row `fixes.csv` (byte-identical). 1 MUST-FIX and 4 SHOULD-FIX were fixed with tests (D-049–D-052).

**Decided.** D-037–D-052 (run defaults; Shane can change any).

**Left open.** Review nits: `base_url` is not validated (a base `not a url` builds); a base ending in `&` with no `?` gets `?` appended (`…/p&?utm_…`), and no row pins this; eval does not refuse a shrunken manifest (pytest does); CSV error line numbers point at the last line of a multi-line quoted record. Also: spreadsheet formula injection in `fixes.csv` raw values (a raw `=…` is written as is); Phase 3 report, `--suggest fake`; PRD Q1–Q14 at defaults; persona-lab still unreadable (D-038).

**Gate (local, phase-2 head).** Base `24fa950`: sync 0 · ruff 0 "All checks passed!" · format 0 "28 files already formatted" · mypy 0 "19 source files" · pytest 0 "165 passed". Head: `uv sync --locked` 0 · `uv run ruff check .` 0 "All checks passed!" · `uv run ruff format --check .` 0 "39 files already formatted" · `uv run mypy` 0 "Success: no issues found in 29 source files" · `uv run pytest` 0 "248 passed" · `uv run tagrule eval` 0 "63 cases / 63 match / 0 differ" · `uv run python tools/build_export.py --seed 20261212 --check` 0 "2 of 2 files byte-identical".

**Not verified.** Anything about real analytics exports; the D6 unknown-source names and platform names are UTM vocabulary only (D-027).

**You:** review PR #2, then #3, then the Phase 2 PR, in that order. Answer any PRD Q1–Q14 you disagree with in a local session (it becomes a DECISIONS.md row). Pick the Phase 3 model (report and `--suggest fake`): the recommendation is Sonnet for the report layout or Opus if you want the T02/T03 report wording judged, with Fable not needed. To let runs read persona-lab, add it to the scheduled task's repositories.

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
