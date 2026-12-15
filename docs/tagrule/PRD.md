# tagrule PRD

UTM and campaign-taxonomy governor. Version 1, written 2026-12-12 by an unattended run (see `DECISIONS.md` D-001 onward). Synthetic data only. No model call. Not deployed.

A row in `DECISIONS.md` outranks this document. Section 12 (worked examples) is a contract: tests read the same cases from `fixtures/golden/examples.yaml`.

## 0. At a glance

| | |
|---|---|
| **Who it is for** | Marketing-ops hiring managers reading Shane's build log, and Lab Intelligence prospects whose analytics show `Facebook`, `facebook`, `fb` and `FB ` as four sources. The person running it is a marketing-ops analyst with a terminal. |
| **What was decided** | Naming rules live in one YAML file (`rules/taxonomy.yaml`). Eleven checks (T01–T11) with exact definitions. One normaliser (N1–N4). Proposals come from four fixed methods with fixed confidence tiers (100 / 95 / 80 / 60), never from a model by default. Shares are integer basis points, floored. Decisions D-001 onward in `DECISIONS.md`. |
| **What was left out** | No live analytics connector (GA4, Adobe), no writes back to any ad platform, no hosting, no accounts, no live model call, no learned mappings. The AI suggestion step is a flag that only ever uses a fake model (D-017). |
| **The complete journey** | 1. Edit `rules/taxonomy.yaml`. 2. `tagrule build briefs.csv` turns a campaign brief file into compliant tagged URLs, or refuses each bad row with the check code. 3. `tagrule audit export.csv` reads an analytics/landing-page export, groups every violation, proposes a canonical value with a method and confidence, and estimates the share of sessions affected. 4. Open `report.html`; hand `fixes.csv` to whoever owns the ad accounts. Phase 1 (this kickoff's second PR) builds only the pure checks behind steps 2 and 3. |
| **Why someone comes back in week three** | New campaigns go live weekly and tagging drifts weekly. Re-running the audit on next week's export shows whether the share of affected sessions went down, and which new raw values appeared. The rules file is the thing they keep editing. |
| **Design** | A single static HTML file with no scripts from the network, readable printed. Summary first (k of n sessions, basis points), then the fix list ranked by sessions, then the rules hash and "Not verified". The CSV is the working artefact; the HTML is the explainer. |

## 1. Problem

Campaign tagging is typed by many hands. GA4 does not lowercase UTM values, so `Google` and `google` report as two sources, and a value that no default channel rule matches lands in "Unassigned"; whether stray whitespace survives depends on the tool (not verified, section 15). Channel reports split and attribution is harder to trust. This PRD makes no claim about how often this happens or how long teams take to notice (D-036). tagrule makes the naming rules explicit data, builds links that obey them, and audits an export against them with a fix list a person can act on.

This PRD makes no claim about how common these defects are in real accounts. The synthetic export injects defects at counts chosen in section 8; they are inputs, not findings.

## 2. Users and outcomes

- **Analyst (runs it).** Wants a fix list ranked by sessions, with a proposed canonical value and a reason they can defend.
- **Campaign manager (receives links).** Wants a link builder that refuses a bad brief row and says why, instead of silently "fixing" it.
- **Hiring manager / prospect (reads it).** Wants to see that the rules are data, the checks are exact, and every number in the report can be traced.

## 3. File contracts

### 3.1 `rules/taxonomy.yaml` (input, data)

| Key | Type | Meaning |
|---|---|---|
| `version` | int | Schema version; this PRD defines `1`. |
| `params.required` | list[str] | Param names that must be present with a non-empty value. v1: `utm_source`, `utm_medium`, `utm_campaign`. |
| `params.optional` | list[str] | Further known param names. v1: `utm_content`, `utm_term`, `utm_id`, `utm_source_platform`, `utm_creative_format`, `utm_marketing_tactic` (D-029). v1 requires `params.required` to be exactly the three above, in that order (D-030). |
| `separators.token` | str (1 char) | Canonical in-value separator for source, medium, content, term. v1: `-`. |
| `separators.campaign` | str (1 char) | Canonical separator between campaign tokens. v1: `_`. |
| `sources.vocab` / `mediums.vocab` | list[str] | Canonical values. |
| `sources.aliases` / `mediums.aliases` | map[str, str] | Known non-canonical value → canonical value. Every target must be in the vocab; no alias may equal a vocab entry. |
| `pairs` | map[source, list[medium]] | Allowed (source, medium) pairs. A source with no entry allows no medium. |
| `campaign.tokens` | list | Always `[date, region, product, objective]` in v1. |
| `campaign.date.min_year` / `max_year` | int | Inclusive year range for the date token. v1: 2020–2029. |
| `campaign.region` / `product` / `objective` | list[str] | Token vocabularies. v1 region `na, emea, apac, latam, anz`; product `atlas, beacon, harbor`; objective `awareness, leadgen, retarget, launch, nurture`. |

The loader refuses (exit 2, message names the key) a file that breaks any rule above, a vocab entry that fails its own charset (3.6), or a duplicate entry. The **rules hash** is the SHA-256 of the canonical JSON of the parsed file (keys sorted, no whitespace, UTF-8); the report prints it.

The v1 vocabularies are invented sample data for an invented company, "Tamsin Ridge Outfitters" (D-007, D-008). They are not an industry standard.

### 3.2 `briefs.csv` (input to `build`, Phase 2)

Header, exact order: `brief_id,base_url,source,medium,date,region,product,objective,content,term`. `content` and `term` may be empty. UTF-8, comma, RFC 4180 quoting.

### 3.3 `links.csv` (output of `build`, Phase 2)

`brief_id,status,url,codes`. `status` is `OK` or `REFUSED`. `url` is empty when refused. `codes` is a `;`-joined list of check codes (empty when OK).

### 3.4 `export.csv` (input to `audit`)

`row_id,date,landing_page_url,sessions`. `row_id` unique string; `date` `YYYY-MM-DD` (carried, not checked); `sessions` a non-negative integer. A row that breaks this contract stops the run with exit 2 and the row id; it is never silently skipped.

### 3.5 `fixes.csv` (output of `audit`, Phase 2)

`slot,field,raw,proposed,method,confidence,codes,rows,sessions`, one line per distinct (slot, field, raw) with at least one finding, sorted by `sessions` descending, then `slot` order (4.4), then `raw` ascending by code point.

### 3.6 Charsets

- Token kind (source, medium, content, term): `^[a-z0-9]+(-[a-z0-9]+)*$`
- Campaign kind: `^[a-z0-9]+(_[a-z0-9]+)*$`

ASCII only. Anything else is a T07 finding.

### 3.7 `report.html` (output of `audit`, Phase 3) — see section 9.

## 4. Parsing and normalisation

### 4.1 Query parsing (Q-rules)

- **Q1.** Cut the URL at its first `#` (the fragment is ignored). The query is the text after the first `?` in what remains. No `?` there means no params; a `?` inside the fragment does not count.
- **Q2.** Split the query on `&`; drop empty pieces. Split each piece on its first `=`; a piece with no `=` has value `""`.
- **Q3.** Decode key and value: first replace `+` with a space, then percent-decode as UTF-8; an invalid byte sequence becomes U+FFFD.
- **Q4.** A key's **identity** is the decoded key with whitespace trimmed and A–Z lowercased.
- **Q5.** A URL is **tagged** if any key identity starts with `utm`. An untagged URL gets no checks and is counted separately (D-014).

### 4.2 Value normaliser (N-rules)

`normalise(value, kind)` where `kind` is `token` or `campaign` and `value` is already decoded:

- **N1.** Trim leading and trailing whitespace (space, tab, CR, LF).
- **N2.** Lowercase ASCII A–Z only. Other characters are left as they are.
- **N3.** Replace every maximal run of separator-class characters — space, tab, CR, LF, `_`, `-`, `.`, `/` — with the kind's canonical separator (`-` for token, `_` for campaign).
- **N4.** Strip the canonical separator from both ends.

The normaliser never deletes letters or digits and never applies a vocabulary. It is idempotent: `normalise(normalise(v, k), k) == normalise(v, k)` (a property test in Phase 1).

### 4.3 Matching (M-rules)

`match(raw, vocab, aliases)` proposes a canonical value. Let `v = normalise(raw, kind)`.

- **M1.** `v` in `vocab` → proposal `v`, confidence 100; method `EXACT` if `raw == v`, else `NORMALISE`.
- **M2.** `v` is an alias key → proposal is the alias target, method `ALIAS`, confidence 95.
- **M3.** Otherwise compute the optimal-string-alignment distance (Damerau–Levenshtein where an adjacent transposition costs 1 and no substring is edited twice) from `v` to every vocab entry. Aliases are not candidates. Let `d` be the smallest distance and `max_d` be 1 if `len(v) <= 4`, else 2 (length of the **normalised** `v`, in code points).
  - `d > max_d` → no proposal, method `UNMAPPED`, confidence 0.
  - two or more vocab entries at distance `d` → no proposal, method `AMBIGUOUS`, confidence 0.
  - exactly one entry at distance `d` → that entry, method `EDIT`, confidence 80 if `d == 1`, 60 if `d == 2`.

Confidence is a fixed tier attached to the method, not a calibrated probability (D-011). Ties are never broken (D-012).

### 4.4 Slots and order

A finding belongs to a **slot**. Slot order: `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`, then any further optional params in taxonomy order (D-029), `pair`, then key findings (`key:<raw key>`) in URL order. Within a finding, codes are listed in ascending code order.

## 5. Checks (T-codes)

`check_url(url, rules)` returns `UNTAGGED` or a list of findings. A finding is `{slot, field, raw, codes[], proposed, method, confidence, detail}`. `field` is `value`, `key` or `pair`. A clean URL returns an empty list. Each param is checked on the value of its **first** occurrence (by key identity).

| Code | Name | Fires when (exactly) |
|---|---|---|
| T01 | MISSING | A required param has no key whose identity equals its name, or its first value normalises to the empty string (empty, whitespace only, or separators only). No other value check runs for that param. Proposal none, method `NONE`, confidence 0. |
| T02 | DUPLICATE | More than one key has the same identity. `detail` lists the later raw values in URL order. |
| T03 | PARAM_NAME | A key's identity starts with `utm` and the raw decoded key is not exactly a known param name. If the identity is a known name: proposal is that name, `NORMALISE`, 100, and the value is used as that param. Otherwise the proposal is M3 applied to the identity itself against the known names (no normaliser and no aliases for keys: `v` = identity), and the value is **not** used as any param. If two keys share an identity (e.g. `UTM_Source` and `utm_source`), T02 goes on that param's slot, the first in URL order is the one used, and each non-exact key also gets its own T03 key finding. |
| T04 | CASING | The decoded value contains any A–Z. |
| T05 | WHITESPACE | The decoded value contains a space, tab, CR or LF anywhere. |
| T06 | SEPARATOR | Let `s` = the decoded value after N1 and N2. `s` contains a character from `_ - . /` other than the kind's canonical separator, or two adjacent characters from `_ - . /`, or starts or ends with one. |
| T07 | CHARSET | The normalised value fails the kind's charset (3.6). |
| T08 | UNKNOWN_VALUE | Source or medium only: the normalised value is neither in the vocab nor an alias key. Proposal from M3. |
| T09 | ALIAS | Source or medium only: the normalised value is an alias key. Proposal from M2. |
| T10 | PAIR | Source and medium both **resolve** (normalised value in vocab, or alias target) and the medium is not in `pairs[source]`. Slot `pair`, field `pair`, raw `"<source>/<medium>"` of the resolved values, proposal none, `NONE`, 0. A value resolved only by `EDIT` does not resolve. |
| T11 | CAMPAIGN_PATTERN | The normalised campaign fails the pattern in 5.1. `detail` lists the reasons. |

**Proposal for a value finding** (one per slot, shared by all its codes):

- Source, medium: `match(raw, vocab, aliases)`.
- Campaign: see 5.1.
- Content, term and any further optional param: the normalised value with `EXACT` if raw equals it, else `NORMALISE`, 100, if it passes the charset; else none, `UNMAPPED`, 0. An optional param whose value normalises to the empty string gets no finding, or only T02 with proposal none, `NONE`, 0 (D-026, D-034).
- With T02, the proposal is computed from the first value; if the first value is clean, the proposal is that value, `EXACT`, 100.

### 5.1 Campaign pattern

Split the normalised campaign on `_`.

- **P1.** Not exactly 4 tokens → reasons `[TOKEN_COUNT]`; stop.
- **P2.** `DATE` if token 1 is not 6 ASCII digits `YYYYMM` with `min_year <= YYYY <= max_year` and `01 <= MM <= 12`.
- **P3–P5.** `REGION`, `PRODUCT`, `OBJECTIVE` if tokens 2, 3, 4 are not in their vocab.

Reasons are listed in the order TOKEN_COUNT, DATE, REGION, PRODUCT, OBJECTIVE.

**Campaign proposal.** No reasons → the normalised value at 100, method `EXACT` if raw equals it, else `NORMALISE` (D-028). `TOKEN_COUNT` or `DATE` → none, `UNMAPPED`, 0. Otherwise run `match(token, token_vocab, {})` for each failing token: any `UNMAPPED` → none, `UNMAPPED`, 0; else any `AMBIGUOUS` → none, `AMBIGUOUS`, 0; else rebuild the value with each failing token replaced, method `EDIT`, confidence the minimum of the token confidences.

## 6. Share of sessions affected

- A tagged row is **affected** if `check_url` returns at least one finding.
- `share_bps(k, n) = floor(k × 10000 / n)` with integer arithmetic, where `k` is affected sessions and `n` is sessions over **tagged** rows (D-013). `n == 0` → `n/a`.
- Display: `"<k> of <n> sessions (<bps // 100>.<bps % 100, two digits>%)"`. Floored, never rounded up, so a displayed share never overstates.
- Untagged sessions are reported on their own line and are not in `n`.
- Per group (fixes.csv line): `rows` = rows with that (slot, field, raw) finding; `sessions` = their session sum. A row can count in several groups; group sessions do not add up to the headline and the report says so.

## 7. Link builder (Phase 2)

For each brief row: build `campaign = date_region_product_objective` joined with `_`; check every field with the same T-checks as a URL value (T01, T04–T11; T02/T03 cannot occur). Default: any finding → `REFUSED` with codes. With `--fix`: a field whose proposal has confidence ≥ 95 (`NORMALISE` or `ALIAS`) is replaced by the proposal; anything else still refuses (D-016). T10 is evaluated after fixes and always refuses. A `base_url` that already has a key with identity starting `utm` → `REFUSED` with code `B01 BASE_HAS_UTM`.

URL assembly: params in order source, medium, campaign, content, term (empty optional fields omitted); appended with `?` if the base has no `?`, else `&` (or nothing extra if the base ends with `?` or `&`); inserted before any `#fragment`. Values are charset-safe, so no encoding is applied.

## 8. Synthetic export: defect-injection spec (Phase 2)

`tools/build_export.py --seed 20261212` writes `fixtures/export.csv` and `fixtures/answer_key.csv` (`row_id,defect,slot`). Python `random.Random(seed)` only; no clock.

- 24 briefs in `fixtures/briefs.csv`, all compliant, built into 24 clean links by the link builder.
- 360 rows. Row `i` (0-based) uses brief `i mod 24`; `row_id` is `r0001`…`r0360`; dates cycle through 2026-11-01…2026-11-30.
- `sessions` drawn uniformly from 1–400 inclusive per row.
- Defects are assigned to rows by one seeded shuffle; at most one injected defect per row. Fixed counts (inputs, chosen for coverage, D-019):

| Defect | Rows | How it is injected | Expected codes |
|---|---|---|---|
| D1 casing drift | 36 | Title-case or upper-case one of source, medium, campaign | T04 |
| D2 whitespace | 18 | Prepend or append `%20`, or replace a separator with `+` | T05 |
| D3 separator | 24 | Swap the canonical separator for another of `_ - . /` | T06 (N3 restores the canonical separator, so no T11) |
| D4 typo | 24 | One OSA edit to source, medium or a campaign vocab token; redrawn until `match` returns the original at `EDIT` 80 | T08 or T11 |
| D5 alias | 18 | Replace source or medium with an alias of the same canonical value | T09 |
| D6 unknown source | 12 | Source from `tiktok, quora, podcast` | T08 (`UNMAPPED`) |
| D7 missing param | 18 | Drop one required param | T01 |
| D8 param-name typo | 12 | Replace a required key with `utm_campain`, `utm_soruce` or `utm_meduim` | T03 + T01 |
| D9 duplicate param | 6 | Append a second `utm_source` with a different vocab value | T02 |
| D10 pair violation | 12 | Replace medium with a vocab medium not allowed for the source | T10 |
| D11 campaign date | 6 | Month `13` or year `2019` | T11 `DATE` |
| D12 untagged | 24 | Strip all `utm` params | UNTAGGED |
| clean | 150 | none | none |

The audit's recall against the answer key ("k of n injected rows flagged with the expected code"; "k of n proposals equal the original value") is a measurement printed by `tagrule eval`, not a claim. No result is stated here because none has been run.

## 9. Report contents (Phase 3)

1. Title, input file name, rules hash, run inputs (no timestamp in the file, so output is byte-identical).
2. Headline: affected sessions as in section 6; affected rows `k of n`; untagged sessions line.
3. Per-code table: code, name, rows, sessions.
4. Fix list: the fixes.csv lines, top 50 by sessions, with method and confidence shown as words and numbers.
5. Variant clusters: for each slot, all distinct raw values seen in the export, clean or not, whose normalised value is the same valid value (charset and, for source/medium/campaign, vocab or pattern pass), listed together when there are two or more (e.g. four spellings of one campaign, E-57).
6. Method legend: what EXACT, NORMALISE, ALIAS, EDIT, AMBIGUOUS, UNMAPPED, NONE mean and their fixed tiers.
7. "Not verified" block, verbatim from section 15, and the synthetic-data notice.

With `--suggest fake` (D-017), groups with `AMBIGUOUS` or `UNMAPPED` get an extra column from the fake model, labelled "fake model suggestion, not a real model"; the deterministic proposal is never replaced.

## 10. CLI (all phases)

`tagrule rules-hash [--rules PATH]` · `tagrule check-url URL [--rules PATH]` (Phase 1) · `tagrule build BRIEFS --out links.csv [--fix]` (Phase 2) · `tagrule audit EXPORT --out DIR [--suggest fake]` (Phases 2–3) · `tagrule eval` (Phase 2). Exit codes: 0 ok, 1 findings present (`check-url`) or refusals (`build`), 2 bad input.

## 11. Determinism and honesty rules

- No network, clock, environment variable or randomness in `src/`. The only randomness is the seeded generator in `tools/`.
- Integers only for counts, shares and confidences.
- Same inputs → byte-identical outputs.
- No invented statistics. Every number in the report is computed from the input files.

## 12. Worked examples (derived by hand)

Taxonomy: `rules/taxonomy.yaml` v1. `d()` is OSA distance. "→" gives the result. Phase column says which phase's tests pin it. Base URL `https://shop.example.com/p` is written `U`; `CAMP` is `202611_na_atlas_leadgen`.

### 12.1 Normaliser (Phase 1)

| # | Input (kind) | Result | Derivation |
|---|---|---|---|
| E-01 | `Google` (token) | `google` | N2 lowercases G. |
| E-02 | `␠␠LinkedIn␠` (token) | `linkedin` | N1 trims; N2 lowercases L, I. |
| E-03 | `Paid_Social` (token) | `paid-social` | N2 → `paid_social`; N3 `_` → `-`. |
| E-04 | `paid social` (token) | `paid-social` | N3 replaces the space run with `-`. |
| E-05 | `e-mail` (token) | `e-mail` | Already canonical separator; unchanged. |
| E-06 | `202611-NA-Atlas-LeadGen` (campaign) | `202611_na_atlas_leadgen` | N2 lowercases; N3 each `-` → `_`. |
| E-07 | `202611__na_atlas_leadgen_` (campaign) | `202611_na_atlas_leadgen` | N3 collapses `__` to `_`; N4 strips the trailing `_`. |
| E-08 | `spring sale` (token) | `spring-sale` | N3. |
| E-09 | `Café` (token) | `café` | N2 lowercases C only; é is left (fails charset later). |
| E-10 | `news.letter` (token) | `news-letter` | N3 `.` → `-`. |

### 12.2 Matching (Phase 1)

Sources vocab unless stated.

| # | Input | Result | Derivation |
|---|---|---|---|
| E-11 | `google` | `google`, EXACT, 100 | In vocab and raw equals normalised. |
| E-12 | `fb` | `facebook`, ALIAS, 95 | `fb` is an alias key. |
| E-13 | `gogle` | `google`, EDIT, 80 | d(gogle, google) = 1 (insert o); len 5 → max 2; no other entry within 2. |
| E-14 | `linkdin` | `linkedin`, EDIT, 80 | d = 1 (insert e); len 7 → max 2; unique. |
| E-15 | `faecbook` | `facebook`, EDIT, 80 | Adjacent transposition `ec`↔`ce` = 1 under OSA. |
| E-16 | `instagarm` | `instagram`, EDIT, 80 | Transposition `ar`↔`ra` = 1. |
| E-17 | `tiktok` | none, UNMAPPED, 0 | Nearest entries are more than 2 edits away. |
| E-18 | `bin` | `bing`, EDIT, 80 | len 3 → max 1; d(bin, bing) = 1; unique. |
| E-19 | `an` (region vocab) | none, AMBIGUOUS, 0 | len 2 → max 1; d(an, na) = 1 (transposition), d(an, anz) = 1 (insert z): a tie. |
| E-20 | `googleads` | none, UNMAPPED, 0 | d(googleads, google) = 3 (delete a, d, s) > max 2. |
| E-21 | `ppc` (mediums) | `cpc`, ALIAS, 95 | Alias checked (M2) before edit distance (M3), though d(ppc, cpc) = 1. |
| E-22 | `Email` (mediums) | `email`, NORMALISE, 100 | Normalises to a vocab entry; raw differs. |
| E-23 | `lnkdin` | `linkedin`, EDIT, 60 | d = 2 (insert i after l, insert e after k); len 6 → max 2; unique. |
| E-24 | `bg` | none, UNMAPPED, 0 | len 2 → max 1; d(bg, bing) = 2; aliases (`fb`) are not candidates. |

### 12.3 Campaign pattern (Phase 1)

| # | Raw campaign | Reasons | Proposal | Derivation |
|---|---|---|---|---|
| E-25 | `202611_na_atlas_leadgen` | none | (clean) | 4 tokens; 2026 in range; 11 valid; all tokens in vocab. |
| E-26 | `2026-11_na_atlas_leadgen` | TOKEN_COUNT | none, UNMAPPED, 0 | N3 turns `-` into `_` → 5 tokens. |
| E-27 | `202613_na_atlas_leadgen` | DATE | none, UNMAPPED, 0 | Month 13. |
| E-28 | `201912_na_atlas_leadgen` | DATE | none, UNMAPPED, 0 | Year 2019 < 2020. |
| E-29 | `202611_na_atlass_leadgen` | PRODUCT | `202611_na_atlas_leadgen`, EDIT, 80 | d(atlass, atlas) = 1; len 6 → max 2; unique. |
| E-30 | `202611_an_atlas_leadgen` | REGION | none, AMBIGUOUS, 0 | As E-19. |
| E-31 | `202611_emea_beacon_lead-gen` | TOKEN_COUNT | none, UNMAPPED, 0 | `lead-gen` → `lead_gen` → 5 tokens. |
| E-32 | `202611_apac_harbr_retargt` | PRODUCT, OBJECTIVE | `202611_apac_harbor_retarget`, EDIT, 80 | d(harbr, harbor) = 1, d(retargt, retarget) = 1; min(80, 80) = 80. |
| E-33 | `202611_latam_harb_retargt` | PRODUCT, OBJECTIVE | none, UNMAPPED, 0 | len(harb) = 4 → max 1; d(harb, harbor) = 2 → UNMAPPED, which wins over retargt's EDIT. |

### 12.4 URL checks (Phase 1)

| # | URL | Findings | Derivation |
|---|---|---|---|
| E-34 | `U?utm_source=google&utm_medium=cpc&utm_campaign=CAMP` | none | All values canonical; google/cpc allowed. |
| E-35 | `U?utm_source=Google&utm_medium=cpc&utm_campaign=CAMP` | utm_source [T04] → `google`, NORMALISE, 100 | Capital G. |
| E-36 | `U?utm_source=google&utm_campaign=CAMP` | utm_medium [T01], NONE, 0 | No medium key; T10 not evaluated (medium does not resolve). |
| E-37 | `U?utm_source=fb&utm_medium=paid-social&utm_campaign=202611_emea_beacon_awareness` | utm_source [T09] → `facebook`, ALIAS, 95 | Alias resolves to facebook; facebook/paid-social allowed, so no T10. |
| E-38 | `U?utm_source=newsletter&utm_medium=cpc&utm_campaign=CAMP` | pair [T10] raw `newsletter/cpc`, NONE, 0 | newsletter allows only email. |
| E-39 | `U?utm_source=tiktok&utm_medium=paid-social&utm_campaign=CAMP` | utm_source [T08] none, UNMAPPED, 0 | As E-17; source does not resolve, so no T10. |
| E-40 | `U?utm_source=google&utm_medium=cpc&utm_source=bing&utm_campaign=CAMP` | utm_source [T02] → `google`, EXACT, 100; detail `[bing]` | First value google is used and is clean. |
| E-41 | `U?utm_source=google&utm_medium=cpc&utm_campain=CAMP` | utm_campaign [T01]; key:utm_campain [T03] → `utm_campaign`, EDIT, 80 | Identity `utm_campain` not a known name; keys are not normalised, so d(utm_campain, utm_campaign) = 1 (insert g; len 11 → max 2); the value is not used, so campaign is missing. |
| E-42 | `U?UTM_Source=google&utm_medium=cpc&utm_campaign=CAMP` | key:UTM_Source [T03] → `utm_source`, NORMALISE, 100 | Identity is `utm_source`; the value google is used and is clean. |
| E-43 | `U?utm_source=linkedin&utm_medium=paid_social&utm_campaign=CAMP` | utm_medium [T06] → `paid-social`, NORMALISE, 100 | `_` is not the token separator; linkedin/paid-social allowed. |
| E-44 | `U?utm_source=%20google&utm_medium=cpc&utm_campaign=CAMP` | utm_source [T05] → `google`, NORMALISE, 100 | Decodes to `␠google`. |
| E-45 | `U?utm_source=google&utm_medium=cpc&utm_campaign=202611_NA_Atlas_LeadGen` | utm_campaign [T04] → `202611_na_atlas_leadgen`, NORMALISE, 100 | Capitals only; normalised value passes the pattern. |
| E-46 | `U?utm_source=google&utm_medium=cpc&utm_campaign=CAMP&utm_content=Hero+Banner` | utm_content [T04, T05] → `hero-banner`, NORMALISE, 100 | `+` decodes to a space (Q3); H, B capital. No T06 (space is not in `_ - . /`). |
| E-47 | `U?utm_source=newsletter&utm_medium=e-mail&utm_campaign=CAMP` | utm_medium [T09] → `email`, ALIAS, 95 | `e-mail` is an alias; resolves to email; newsletter/email allowed. |
| E-48 | `U?utm_source=caf%C3%A9&utm_medium=cpc&utm_campaign=CAMP` | utm_source [T07, T08] none, UNMAPPED, 0 | Decodes to `café`; é fails charset; len 4 → max 1; no entry within 1. |
| E-49 | `U?utm_source=google&utm_medium=&utm_campaign=CAMP` | utm_medium [T01], NONE, 0 | Empty value. |
| E-50 | `U?ref=home` | UNTAGGED | No key identity starts with `utm`. |
| E-51 | `U?utm_source=news.letter&utm_medium=email&utm_campaign=CAMP` | utm_source [T06, T08] → `newsletter`, EDIT, 80 | `.` is a non-canonical separator; normalised `news-letter` is not vocab or alias; d(news-letter, newsletter) = 1 (delete `-`), len 11; EDIT does not resolve, so no T10. |

### 12.5 Share of sessions (Phase 1)

| # | Input | Result | Derivation |
|---|---|---|---|
| E-52 | Tagged rows with sessions 120, 80, 300, 0, 500; rows 1 and 3 affected | `420 of 1000 sessions (42.00%)` | k = 120 + 300 = 420; n = 1000; 420 × 10000 / 1000 = 4200 bps. |
| E-53 | k = 1, n = 3 | 3333 bps, `33.33%` | floor(10000 / 3) = 3333. |
| E-54 | k = 2, n = 3 | 6666 bps, `66.66%` | floor(20000 / 3) = 6666; floored, not rounded to 66.67. |
| E-55 | k = 0, n = 0 | `0 of 0 sessions (n/a)` | n = 0 has no share. |
| E-56 | Rows: tagged affected 200; tagged clean 300; untagged 500 | `200 of 500 sessions (40.00%)`; untagged 500 | Untagged excluded from n; 200 × 10000 / 500 = 4000. |

### 12.6 Variant clusters and link builder (Phase 2)

| # | Input | Result | Derivation |
|---|---|---|---|
| E-57 | Campaign raw values `202611_na_atlas_leadgen`, `202611_NA_atlas_leadgen`, `202611-na-atlas-leadgen`, `␠202611_na_atlas_leadgen` | One cluster of 4 under `202611_na_atlas_leadgen`, 3 non-canonical | Each normalises to the same valid value at confidence 100. |
| E-58 | Brief: base `https://shop.example.com/atlas`, google, cpc, 202611, na, atlas, leadgen | `OK`, `https://shop.example.com/atlas?utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen` | No `?` in base; three required params in order. |
| E-59 | Same, base `https://shop.example.com/p?ref=home`, content `hero-banner` | `OK`, `https://shop.example.com/p?ref=home&utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen&utm_content=hero-banner` | Base has `?`, so `&`; content last before term. |
| E-60 | Same as E-58, base `https://shop.example.com/p#pricing` | `OK`, `https://shop.example.com/p?utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen#pricing` | Query inserted before the fragment. |
| E-61 | E-58 with source `Facebook`, medium `paid-social` | default `REFUSED` `T04`; with `--fix` `OK`, source `facebook` | NORMALISE 100 ≥ 95; facebook/paid-social allowed. |
| E-62 | E-58 with medium `paid-social` and source `gogle`, `--fix` | `REFUSED` `T08` | EDIT 80 < 95, never auto-applied. |
| E-63 | E-58 with source `newsletter`, medium `cpc`, `--fix` | `REFUSED` `T10` | Pair rule always refuses. |

## 13. Acceptance criteria

| ID | Criterion | Phase |
|---|---|---|
| TR-01 | `rules/taxonomy.yaml` loads into a typed model; each loader refusal in 3.1 has a test. | 1 |
| TR-02 | `normalise` matches E-01–E-10 and is idempotent (property test). | 1 |
| TR-03 | `match` matches E-11–E-24; OSA distance has its own tests including transposition. | 1 |
| TR-04 | Campaign parse and proposal match E-25–E-33. | 1 |
| TR-05 | `check_url` matches E-34–E-51, including finding order (4.4). | 1 |
| TR-06 | Share arithmetic and display match E-52–E-56 using integers only. | 1 |
| TR-07 | `tagrule check-url` and `tagrule rules-hash` work from the CLI; rules hash is stable across runs. | 1 |
| TR-08 | Gates pass: `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` (strict), `pytest`; CI runs the same. | 0–1 |
| TR-09 | Link builder matches E-58–E-63; variant clusters match E-57. | 2 |
| TR-10 | `build_export.py --seed 20261212` regenerates byte-identical fixtures; counts match section 8. | 2 |
| TR-11 | `tagrule eval` prints recall per defect type against the answer key as `k of n`. | 2 |
| TR-12 | `report.html` contains every section in 9, no network references, byte-identical across runs. | 3 |
| TR-13 | `--suggest fake` uses only the fake model; no API key read; deterministic proposals unchanged. | 3 |

## 14. Non-goals

Live analytics or ad-platform connectors; writing fixes back anywhere; hosting or a web UI; accounts; real company data; learned or probabilistic matching; real model calls; GA4 channel-grouping rules; click-ID params (`gclid`, `fbclid`) beyond ignoring them; non-ASCII canonical values.

## 15. Not verified

- The invented company name "Tamsin Ridge Outfitters" and product names `atlas`, `beacon`, `harbor` have not been checked against real trademarks or companies (D-007).
- The v1 vocabularies and pairs are illustrative; no claim that they match any real team's taxonomy or any analytics vendor's defaults (D-008).
- The confidence tiers (100/95/80/60) are fixed labels, not measured precision (D-011).
- How often these defects occur in real exports: not measured; the synthetic counts in section 8 are inputs.
- Statements in section 1 and D-029 about GA4 (it does not lowercase UTM values; unmatched channels land in "Unassigned"; it reads `utm_id`, `utm_source_platform`, `utm_creative_format`, `utm_marketing_tactic`) come from the 2026-12-12 review's domain knowledge, not from a check against Google's documentation in this repo. Whether GA4 or other tools keep leading or trailing whitespace in a UTM value is not verified.
- Which value an analytics tool keeps when a UTM param is repeated (T02) is not verified; tagrule uses the first value as its own rule.
- The persona-lab PRD and NEXT.md formats were not readable from this run (rate limits); this PRD's layout follows persona-lab's PR #1 body and CLAUDE.md (D-004).

## 16. Decisions for Shane

Each has a default in force now; change it with a new DECISIONS.md row.

| Q | Question | Default in force |
|---|---|---|
| Q1 | Company name for the synthetic data. | "Tamsin Ridge Outfitters", unverified (D-007). |
| Q2 | Are the v1 vocabularies and pairs the right sample (e.g. add tiktok, add `affiliate` medium)? | As in `rules/taxonomy.yaml` (D-008). |
| Q3 | Share denominator: tagged sessions or all sessions? | Tagged; untagged on its own line (D-013). |
| Q4 | Floor or round the displayed share? | Floor (D-013). |
| Q5 | Confidence tiers and the `max_d` length rule. | 100/95/80/60; `max_d` 1 if len ≤ 4 else 2 (D-011). |
| Q6 | Link builder `--fix` threshold. | ≥ 95 (NORMALISE, ALIAS) only (D-016). |
| Q7 | Campaign pattern: 4 tokens, or allow an optional 5th variant token? | 4 tokens; variants go in `utm_content` (D-010). |
| Q8 | Licence. | MIT intended, as persona-lab; no LICENSE file until Shane confirms (D-021). |
| Q9 | Model for Phase 2 (export generator, audit, builder). | Opus (ordinary code with exact specs); Fable only if the audit grouping turns out to interact with T02/T03 in ways the examples miss (D-006). |
| Q10 | Merge policy for tagrule. | Draft PRs only, stacked, never merged by Claude (D-001). |
| Q11 | Should `utm_term` (often a paid-search keyword with spaces, filled in by the ad platform) be free text instead of a token? Today `hiking boots` gets T05 and a proposal `hiking-boots` at 100. | Token kind, as D-009 (D-035). |
| Q12 | Rename the `video` medium (GA4's default channel group may read plain `video` as organic) to `paid-video` or `cpv`; add `organic-social` for reddit, an `affiliate` medium, `googleads` / `google-ads` aliases? | As in `rules/taxonomy.yaml` (D-008, D-035). |
| Q13 | Report two headline shares (findings in source/medium/campaign/pair vs any finding), and split untagged sessions by click ID (`gclid`, `fbclid`, `msclkid`)? | One headline share; one untagged line (D-013, D-014, D-035). |
| Q14 | Add a named check for unresolved ad-platform macros (`{keyword}`, `{{campaign.name}}`)? | No; they surface as T07 (D-035). |

## Appendix A. `rules/taxonomy.yaml` v1 (verbatim)

```yaml
# tagrule taxonomy v1 for the invented company "Tamsin Ridge Outfitters" (D-007).
# This is sample data, not an industry standard (D-008). PRD section 3 defines every field.
version: 1

params:
  required: [utm_source, utm_medium, utm_campaign]
  # GA4 also reads utm_id, utm_source_platform, utm_creative_format and utm_marketing_tactic;
  # they are known here so a correct key is not a T03 finding (D-029).
  optional: [utm_content, utm_term, utm_id, utm_source_platform, utm_creative_format, utm_marketing_tactic]

# Canonical separator inside a value, by kind (D-009). Separator characters are _ - . /
separators:
  token: "-"      # utm_source, utm_medium, utm_content, utm_term
  campaign: "_"   # utm_campaign

sources:
  vocab: [google, bing, linkedin, facebook, instagram, youtube, newsletter, partner, reddit]
  aliases:
    fb: facebook
    ig: instagram
    li: linkedin
    yt: youtube
    adwords: google
    email-newsletter: newsletter

mediums:
  vocab: [cpc, paid-social, organic-social, email, referral, display, video]
  aliases:
    ppc: cpc
    paidsocial: paid-social
    social-paid: paid-social
    e-mail: email

# Allowed (source, medium) pairs. A source not listed here allows no medium.
pairs:
  google: [cpc, display, video]
  bing: [cpc]
  linkedin: [paid-social, organic-social]
  facebook: [paid-social, organic-social]
  instagram: [paid-social, organic-social]
  youtube: [video, organic-social]
  newsletter: [email]
  partner: [referral]
  reddit: [paid-social]

# utm_campaign = {yyyymm}_{region}_{product}_{objective} (D-010)
campaign:
  tokens: [date, region, product, objective]
  date:
    min_year: 2020
    max_year: 2029
  region: [na, emea, apac, latam, anz]
  product: [atlas, beacon, harbor]
  objective: [awareness, leadgen, retarget, launch, nurture]
```
