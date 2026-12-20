# tagrule: LinkedIn drafts

Drafts for Shane to edit, written 2026-12-20 by an unattended closeout run (D-081). Not posted and **not added to the Lab Intelligence Ledger**; the run brief forbids editing any artifact. Byline: Shane LaBounty, Principal, Lab Intelligence.

Guardrails applied: every figure was printed by a command in this repository, named beside it in "Figures used"; no career facts about Shane; no client or client result (tagrule is a sample build on synthetic data); no employer named; no years-of-experience line; none of the banned phrases.

## Dedupe check

The Ledger's post list (205 posts, read-only on 2026-12-20) has no tagrule post and no post mentioning UTM, naming or taxonomy. Close themes already queued, which the drafts below avoid repeating:

- crm-hygiene #160: a "sure match" auto-merge rule that would have merged two different people. Angle B below is also about not auto-applying a guess, so it is framed around links going out the door, not record matching. **Read them side by side before queueing both.**
- bracketry #115 ("no rule can separate them, my software stops") and crm-hygiene: ties. Ties stay out of these drafts.
- Several countertop-reserve posts on "tests were green": angle D (unused) is near them.

## Harvested angles

| # | Working hook | Pillar | Anchor (command and output) | Source passage | Why it is new | Guardrail risk |
|---|---|---|---|---|---|---|
| A | One channel, eight spellings, eight rows in the report | MarTech | `tagrule audit fixtures/export.csv --out out/demo --suggest fake` → `utm_medium organic-social: 8 raw values, 7 non-canonical`; `variant clusters: 28` | README "What it is": "one source shows up as `Facebook`, `facebook`, `fb` and ` facebook`, and channel reports split"; `docs/DEMO.md` stop 6 | No UTM or taxonomy post in the Ledger | Synthetic counts must be called synthetic. Drafted. |
| B | My link builder refuses more than it fixes, on purpose | MarTech / AI | `tagrule build fixtures/demo_briefs.csv --out out/demo/demo_links_fix.csv --fix` → `4 briefs: 2 OK, 2 REFUSED` (the `gogle` typo stays refused) | `docs/DEMO.md` stop 4: "only NORMALISE and ALIAS proposals (confidence 95 or more) are applied … the `gogle` typo (EDIT 80) … still refused"; D-016: "an 80 or 60 guess is never written into a live link" | No link-builder post; close to crm-hygiene #160 in lesson | Overlap with #160. Drafted with a different anchor. |
| C | A headline share that can't overstate | Impact | `tagrule audit …` → `affected: 38969 of 69879 sessions (55.76%)`, `untagged: 5535 sessions in 24 rows (not in the share)` | PRD section 6: "Floored, never rounded up, so a displayed share never overstates"; D-013 | New topic, but close to the Ledger's rounding posts (countertop-reserve #38) | Easy to misread 55.76% as a real-world rate. **Unused.** |
| D | Perfect recall on my own test file proves almost nothing | AI | `tagrule eval` → `D1 casing drift: 36 of 36 rows flagged with T04 …`, `clean: 150 of 150 rows with no finding` | D-051: "all recall is measured on synthetic rows injected to fit these rules, so it is not evidence about real exports" | Honest-eval angle; near the "green tests" posts | "36 of 36" reads like a performance claim if quoted without D-051. **Unused.** |

Recommendation: A first (newest topic, clearest for a marketing reader), then B only if #160 has gone out a while before it.

## Draft A (MarTech)

> One channel. Eight spellings. Eight rows in the report.
>
> I built a small tool called tagrule to test a belief I hold about campaign tagging: the fix is a written rule plus a check, not a cleanup project every quarter.
>
> It's a sample build on synthetic data for a made-up outdoor brand, with mistakes injected on purpose. Run against that test export, the audit found one medium, organic-social, spelled eight different ways: capitals, spaces, dots, slashes, underscores. Seven of the eight weren't the agreed spelling. Across the file it found 28 groups like that, each one a channel report quietly split into pieces.
>
> None of those mistakes is hard to spot on its own. What's hard is that nobody owns the spelling. So the tool keeps the rules in one plain file a person edits: the allowed sources, the allowed mediums, which pairs make sense, the campaign name pattern. Every check reads that file, and the report prints a fingerprint of it, so you always know which version of the rules produced a number.
>
> The rules file is the part I'd want a team to keep editing. A new campaign goes out, a new spelling shows up, you add a line instead of fixing a dashboard.
>
> Where does your team's tagging standard actually live today: a document, a spreadsheet, or one person's head?
>
> #marketingops #martech #campaignoperations #dataquality

Figures used: "eight", "Seven of the eight" and "28" are from `tagrule audit fixtures/export.csv --out out/demo --suggest fake` (`utm_medium organic-social: 8 raw values, 7 non-canonical`; `variant clusters: 28`), run 2026-12-20. Synthetic export, injected defects (PRD section 8).

## Draft B (MarTech / AI)

> My link builder refuses more than it fixes. That's on purpose.
>
> In tagrule, a sample tool I built on synthetic data, you hand it a sheet of campaign briefs and it builds the tagged links. When a field breaks the naming rules, it has two choices: fix it or refuse the row.
>
> I let it fix only two kinds of thing on its own: capitals and spacing, and known nicknames like "fb" for facebook. Those can't change what the value means.
>
> A typo is different. If someone types "gogle", the tool can see that "google" is one letter away. It shows that guess to a person, with a label that says how it got there. It never writes the guess into a link. In the demo, four test briefs go in with fixing switched on: two come out as links, two are refused, and the typo is one of the refused.
>
> A wrong link doesn't fail loudly. It goes out, the clicks land under the wrong source, and someone finds out weeks later in a report. A refusal costs someone a quick look before launch. That trade is the whole design.
>
> Where do you draw the line between what your tools may fix on their own and what needs a human to look?
>
> #marketingops #martech #automation #campaignoperations

Figures used: "four test briefs … two come out as links, two are refused" is from `tagrule build fixtures/demo_briefs.csv --out out/demo/demo_links_fix.csv --fix` (`4 briefs: 2 OK, 2 REFUSED`), run 2026-12-20 via `bash tools/demo.sh`. No other figure appears.

## Unused angles

- **C. A headline share that can't overstate** (Impact). Floored to two decimals, untagged traffic kept out of the denominator. Held back: close to the Ledger's rounding posts, and the synthetic 55.76% invites being read as a real rate.
- **D. Perfect recall on my own test file proves almost nothing** (AI). Every injected defect caught, because the generator was written to the same rules (D-051). Held back: near the queued "green tests" posts; works better later as a standalone honesty post.
