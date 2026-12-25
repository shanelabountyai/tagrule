# tagrule: exec brief (draft)

Draft for Shane to edit. Shane LaBounty, Lab Intelligence (title for Shane to add). A sample build on synthetic data: no client, no real account, not deployed. Every number below was printed by a command in this repository, named beside it.

## At a glance

| | |
|---|---|
| **Who it is for** | A marketing-ops analyst who owns campaign tagging and wants a fix list ranked by sessions, with a reason for each fix they can defend. A campaign manager who wants a bad link refused rather than "fixed" by guesswork. Readers of the build log (hiring managers, prospects) who want to see rules kept as data and every number traceable to a command. |
| **What was decided** | The naming rules live in one file a person edits, not in code. Eleven checks, each with an exact definition. A proposed fix carries one of four fixed methods and a fixed confidence label (100, 95, 80, 60); the labels are not measured precision. When two canonical values are equally close, the tool proposes nothing rather than pick one. The headline share is floored, so it never overstates. The link builder applies only sure fixes on its own. 82 numbered decisions are in `docs/tagrule/DECISIONS.md`. |
| **What was left out** | No live connection to an analytics or ad platform, and nothing written back to one. No hosting, accounts or real AI model: the one "AI" option is a labelled fake that fills a column for the lines with no rule-based proposal. No learned or probabilistic matching. Real exports were never tested. |
| **The complete journey** | Edit the rules file → build tagged links from a brief file (bad rows refused with a code) → audit an analytics export → open the one-page report and hand `fixes.csv` to whoever owns the ad accounts → re-run next week. `bash tools/demo.sh` runs all of it on the synthetic data, offline. |
| **Why someone comes back in week three** | New campaigns go out every week and tagging drifts every week. The rules file is what the team keeps editing, and re-running the audit on next week's export shows whether the affected share went down and which new spellings appeared. That is the intended use; nobody has used it, so it is not a finding. |
| **Design** | One static HTML page with no scripts and no links, summary first: run inputs, the headline share, findings by check, the top 50 fixes ranked by sessions, the spellings that collapse to one value, what each method means, and what was not verified. The CSV is the working file; the page explains it. |

![Top of the committed example report: run inputs, the headline share and the findings by check code](brief/report-top.png)

*Top of `docs/demo/report.html`, the output of `tagrule audit fixtures/export.csv --out docs/demo --suggest fake` on the synthetic export. Screenshot taken 2026-12-20 with Playwright Chromium at 1280 px wide, device scale factor 2.*

## The problem it is built around

Campaign links are typed by many people. One source ends up as `Facebook`, `facebook`, `fb` and ` facebook`, and a channel report can split into several rows. tagrule's position is that the fix is a written rule plus a check, not a cleanup project each quarter. That is the design premise, not a measured claim about how often this happens (PRD section 1 makes no frequency claim).

## What the build shows, on synthetic data

All figures are from the invented company "Tamsin Ridge Outfitters" and a 360-row export with defects injected at counts chosen for coverage (PRD section 8). They describe this test file, not any real account.

- `tagrule audit fixtures/export.csv --out out/demo --suggest fake` prints `affected: 38969 of 69879 sessions (55.76%)` and `affected rows: 186 of 336 tagged rows`, and keeps `untagged: 5535 sessions in 24 rows (not in the share)` on its own line.
- The same command writes 118 fix lines (`fixes: 118 lines`) and finds 28 groups of spellings that collapse to one valid value (`variant clusters: 28`); one medium shows up as `8 raw values, 7 non-canonical`.
- `tagrule build fixtures/demo_briefs.csv … --fix` prints `4 briefs: 2 OK, 2 REFUSED`: a capitalisation fix is applied, but a one-letter typo guess (`gogle`) and a source/medium pair the rules do not allow are still refused.
- `tagrule eval` prints `63 cases / 63 match / 0 differ`: the code reproduces all 63 worked examples derived by hand in the PRD. Its recall lines (every injected defect type caught, `clean: 150 of 150 rows with no finding`) show the checks catch what the generator injects. Because the generator was written to the same rules, that is not evidence about real exports (D-051).

## Decisions that shaped it

1. **Rules are data.** Vocabularies, aliases, allowed source/medium pairs and the campaign pattern sit in `rules/taxonomy.yaml`. The report prints a hash of the rules, so a result always names the exact rules it used.
2. **Refuse, don't guess.** The link builder auto-applies only normalising and known aliases (confidence 95 or more). An edit-distance guess is shown by `check-url` and `audit` for a person to judge, but never written into a link; `build` refuses the row with its check code (D-016).
3. **Ties stay ties.** Two equally close canonical values give "ambiguous" and no proposal (D-012).
4. **Labels, not probabilities.** Confidence is a fixed tier attached to the method. The report says so wherever it shows one (D-011).
5. **A share that never overstates.** Affected sessions over tagged sessions, floored to two decimals; untagged traffic is reported separately (D-013).
6. **The AI step is a labelled fake.** `--suggest fake` fills a clearly labelled column for lines with no deterministic proposal. It never replaces one, and `fixes.csv` is byte-identical with or without it (D-017, D-061).

## What it costs

Nothing found. The tool runs on the user's own machine from a clone. The repository is public, with no Pages site, no deployments, no releases and one CI workflow (`ci`). This run could not read the repository's secrets, variables, environments or webhooks, so it does not claim they are empty (D-080).

## What is next (Shane's calls)

- Decide the D-076 rules, starting with refusing control characters in `base_url`.
- Answer any PRD section 16 question (Q1–Q14) you disagree with, especially Q11 (treat `utm_term` as free text) and Q13 (two headline shares).
- Confirm the licence (MIT intended, D-021).
- Fix two lines of README copy that predate D-070 (`docs/tagrule/CLOSEOUT.md`, "Copy for Shane").
- Pick which LinkedIn draft, if any, goes into the Ledger (`docs/tagrule/LINKEDIN-DRAFTS.md`).
