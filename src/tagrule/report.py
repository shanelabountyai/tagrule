"""Static HTML report, PRD 3.7 and 9 (D-018, D-055-D-060). Stdlib only; pure: an AuditResult in, bytes out.

No clock, environment, network or randomness: the same inputs give the same bytes. The page has no
scripts and no links, so opening it makes no network request.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from html import escape

from tagrule.audit import AuditResult, Group
from tagrule.checks import CODE_NAMES

TOP_N = 50  # PRD 9 item 4

GroupKey = tuple[str, str, str | None]

# PRD 9 item 6. (method, tier as printed, meaning). Tiers are fixed labels (D-011), not measured precision.
METHOD_LEGEND: tuple[tuple[str, str, str], ...] = (
    ("EXACT", "100", "the raw value already is the canonical value"),
    (
        "NORMALISE",
        "100",
        "trimming, lowercasing A-Z and canonical separators turn the raw value into a canonical value",
    ),
    ("ALIAS", "95", "the normalised value is a known alias in the rules file"),
    (
        "EDIT",
        "80 or 60",
        "exactly one vocabulary entry is 1 (80) or 2 (60) edits away; a guess, never auto-applied",
    ),
    ("AMBIGUOUS", "0", "two or more entries are equally close; ties are never broken, so no proposal"),
    ("UNMAPPED", "0", "not in your taxonomy and nothing close enough; no proposal"),
    ("NONE", "0", "nothing to propose: a missing value or a pair rule"),
)
# A few words per fix line (D-059); the legend in section 6 has the full meaning.
_SHORT = {
    "EXACT": "already canonical",
    "NORMALISE": "fixed by normalising",
    "ALIAS": "known alias",
    "EDIT": "nearest entry, a guess",
    "AMBIGUOUS": "a tie, no proposal",
    "UNMAPPED": "not in your taxonomy",
    "NONE": "nothing to propose",
}

# PRD 9 item 7: verbatim from PRD section 15 (D-058). tests/test_report.py fails if the two differ.
NOT_VERIFIED: tuple[str, ...] = (
    'The invented company name "Tamsin Ridge Outfitters" and product names `atlas`, `beacon`, `harbor` '
    "have not been checked against real trademarks or companies (D-007).",
    "The v1 vocabularies and pairs are illustrative; no claim that they match any real team's taxonomy "
    "or any analytics vendor's defaults (D-008).",
    "The confidence tiers (100/95/80/60) are fixed labels, not measured precision (D-011).",
    "How often these defects occur in real exports: not measured; the synthetic counts in section 8 "
    "are inputs.",
    "Statements in section 1 and D-029 about GA4 (it does not lowercase UTM values; unmatched channels "
    'land in "Unassigned"; it reads `utm_id`, `utm_source_platform`, `utm_creative_format`, '
    "`utm_marketing_tactic`) come from the 2026-12-12 review's domain knowledge, not from a check "
    "against Google's documentation in this repo. Whether GA4 or other tools keep leading or trailing "
    "whitespace in a UTM value is not verified.",
    "Which value an analytics tool keeps when a UTM param is repeated (T02) is not verified; tagrule "
    "uses the first value as its own rule.",
    "The persona-lab PRD and NEXT.md formats were not readable from this run (rate limits); this PRD's "
    "layout follows persona-lab's PR #1 body and CLAUDE.md (D-004).",
)

SYNTHETIC_NOTICE = (
    "The fixtures in the tagrule repository are synthetic: an invented company and defects injected at"
    " chosen counts (PRD section 8). This report describes only the export named in section 1."
    " tagrule made no model call and no network request; it is not deployed."
)

_WHITESPACE = {" ": "␠", "\t": "␉", "\r": "␍", "\n": "␊"}  # D-057

_CSS = """
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#111;background:#fff;margin:0}
main{max-width:72rem;margin:0 auto;padding:1rem}
h1{font-size:1.6rem;margin:.5rem 0}
h2{font-size:1.25rem;margin:2rem 0 .5rem;border-bottom:2px solid #111}
.notice{border:2px solid #111;padding:.5rem .75rem}
.headline{font-size:1.25rem;font-weight:700}
.wrap{overflow-x:auto;margin:.5rem 0}
.wrap:focus{outline:2px solid #111}
table{border-collapse:collapse;width:100%}
caption{text-align:left;font-weight:700;padding:.25rem 0}
th,td{border:1px solid #555;padding:.25rem .4rem;text-align:left;vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
code{font-family:ui-monospace,Menlo,Consolas,monospace;background:#eee;padding:0 .2rem;overflow-wrap:anywhere}
td code{white-space:nowrap}
.small{font-size:.875rem}
@media print{body{font-size:11pt}main{max-width:none;padding:0}.wrap{overflow:visible}
h2{break-after:avoid}tr{break-inside:avoid}}
""".strip()


@dataclass(frozen=True)
class ReportInputs:
    """PRD 9 item 1: what the run read. File names only, never a path (D-056)."""

    export_name: str
    export_sha256: str
    rules_name: str
    rules_hash: str
    version: str


def mark_whitespace(raw: str) -> str:
    """Plain text with space, tab, CR and LF drawn as ␠ ␉ ␍ ␊ (D-057); no HTML escaping."""
    return "".join(_WHITESPACE.get(c, c) for c in raw)


def visible(raw: str | None) -> str:
    """HTML-escaped raw value with whitespace drawn (D-057). Absent prints (absent), as in fixes.csv."""
    if raw is None:
        return "(absent)"
    if raw == "":
        return "(empty)"
    return "".join(_WHITESPACE.get(c, escape(c)) for c in raw)


def _code(raw: str | None) -> str:
    return f"<code>{visible(raw)}</code>"


def _inline(s: str) -> str:
    """Escape prose and render `backticks` as code."""
    return re.sub(r"`([^`]*)`", r"<code>\1</code>", escape(s))


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _table(caption: str, head: list[tuple[str, bool]], body: list[list[str]], numeric: set[int]) -> str:
    cols = "".join(f'<th scope="col"{" class=n" if num else ""}>{escape(h)}</th>' for h, num in head)
    lines = [
        f'<div class="wrap" role="region" aria-label="{escape(caption)}" tabindex="0">',
        f"<table>\n<caption>{escape(caption)}</caption>\n<thead><tr>{cols}</tr></thead>\n<tbody>",
    ]
    for row in body:
        cells = "".join(f"<td{' class=n' if i in numeric else ''}>{c}</td>" for i, c in enumerate(row))
        lines.append(f"<tr>{cells}</tr>")
    lines.append("</tbody>\n</table>\n</div>")
    return "\n".join(lines)


def _inputs(inputs: ReportInputs, suggest: bool) -> str:
    rows = [
        ["Export file", _code(inputs.export_name)],
        ["Export SHA-256", _code(inputs.export_sha256)],
        ["Rules file", _code(inputs.rules_name)],
        ["Rules hash (SHA-256 of the canonical rules)", _code(inputs.rules_hash)],
        ["tagrule version", _code(inputs.version)],
        [
            "Fake suggestions",
            "on: fake model, not a real model (<code>--suggest fake</code>)" if suggest else "off",
        ],
    ]
    return _table("What this run read", [("Input", False), ("Value", False)], rows, set())


def _headline(r: AuditResult) -> str:
    return "\n".join(
        [
            f'<p class="headline">Affected: {escape(r.headline)}</p>',
            "<ul>",
            f"<li>Affected rows: {r.affected_rows} of {r.tagged_rows} tagged rows.</li>",
            f"<li>Untagged: {r.untagged_sessions} sessions in {_plural(r.untagged_rows, 'row')}"
            " with no utm parameter; they are not in the share.</li>",
            "<li>A tagged row is affected when it has at least one finding. The share is affected sessions"
            " over tagged sessions, floored to two decimals, so it never overstates (PRD section 6).</li>",
            "</ul>",
        ]
    )


def _codes_table(r: AuditResult) -> str:
    body = [[c, CODE_NAMES[c], str(rows), str(sessions)] for c, rows, sessions in r.code_table]
    return "\n".join(
        [
            _table(
                "Rows and sessions with each check code",
                [("Code", False), ("Name", False), ("Rows", True), ("Sessions", True)],
                body,
                {2, 3},
            ),
            '<p class="small">A row can carry several codes, so the rows column does not add up to the'
            " affected rows.</p>",
        ]
    )


def _fix_list(groups: list[Group], suggestions: Mapping[GroupKey, str] | None) -> str:
    shown = groups[:TOP_N]
    head = [
        ("#", True),
        ("Slot", False),
        ("Field", False),
        ("Raw value", False),
        ("Proposed", False),
        ("Method", False),
        ("Confidence", True),
        ("Codes", False),
        ("Rows", True),
        ("Sessions", True),
    ]
    if suggestions is not None:
        head.append(("fake model suggestion, not a real model", False))
    body: list[list[str]] = []
    for i, g in enumerate(shown, start=1):
        p = g.proposal
        row = [
            str(i),
            visible(g.slot),
            g.field,
            _code(g.raw),
            "(none)" if p.value is None else _code(p.value),
            f'{p.method}<br><span class="small">{_SHORT[p.method]}</span>',
            f"{p.confidence} (fixed tier)",
            "<br>".join(f"{c} {CODE_NAMES[c]}" for c in g.codes),
            str(g.rows),
            str(g.sessions),
        ]
        if suggestions is not None:
            text = suggestions.get((g.slot, g.field, g.raw))
            row.append("" if text is None else escape(text))
        body.append(row)
    return "\n".join(
        [
            f"<p>Ranked by sessions; showing {len(shown)} of {len(groups)} lines; the full list is"
            " fixes.csv.</p>",
            '<p class="small">A row can be in several lines, so line sessions do not add up to the headline.'
            " Confidence is a fixed tier by method, not measured precision.</p>",
            _table("Proposed fixes, one line per slot, field and raw value", head, body, {0, 6, 8, 9}),
        ]
    )


def _clusters(r: AuditResult) -> str:
    intro = (
        "<p>Distinct raw values of one slot that normalise to the same valid value, clean or not"
        " (PRD 9 item 5).</p>"
    )
    if not r.clusters:
        return intro + "\n<p>No slot has two or more raw values that normalise to the same valid value.</p>"
    body = [
        [
            escape(c.slot),
            _code(c.value),
            str(len(c.members)),
            str(c.non_canonical),
            ", ".join(_code(m) for m in c.members),
        ]
        for c in r.clusters
    ]
    head = [
        ("Slot", False),
        ("Canonical value", False),
        ("Raw values", True),
        ("Non-canonical", True),
        ("Spellings seen", False),
    ]
    return intro + "\n" + _table("Variant clusters", head, body, {2, 3})


def _legend() -> str:
    body = [[m, tier, escape(meaning)] for m, tier, meaning in METHOD_LEGEND]
    table = _table(
        "Proposal methods and their fixed confidence tiers",
        [("Method", False), ("Confidence", False), ("Meaning", False)],
        body,
        set(),
    )
    return "\n".join(
        [
            table,
            "<p>Confidence values are fixed labels attached to a method, not measured precision (D-011).</p>",
            "<p>In raw values, ␠ marks a space, ␉ a tab, ␍ a carriage return and ␊ a line feed;"
            " (absent) means the parameter is missing and (empty) an empty string. fixes.csv keeps the"
            " exact characters.</p>",
        ]
    )


def _not_verified() -> str:
    items = "\n".join(f"<li>{_inline(b)}</li>" for b in NOT_VERIFIED)
    return "\n".join(
        [
            '<p class="small">Copied from PRD section 15; section numbers refer to the PRD.</p>',
            f"<ul>\n{items}\n</ul>",
            f'<p class="notice">{escape(SYNTHETIC_NOTICE)}</p>',
        ]
    )


def render_report(
    result: AuditResult,
    inputs: ReportInputs,
    suggestions: Mapping[GroupKey, str] | None = None,
) -> bytes:
    """PRD 9 items 1-7. `suggestions` is None when --suggest is off; keys are (slot, field, raw)."""
    sections = [
        ("1. Run inputs", _inputs(inputs, suggestions is not None)),
        ("2. Headline", _headline(result)),
        ("3. Findings by check code", _codes_table(result)),
        ("4. Fix list", _fix_list(result.groups, suggestions)),
        ("5. Variant clusters", _clusters(result)),
        ("6. Method legend", _legend()),
        ("7. Not verified", _not_verified()),
    ]
    parts = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>tagrule audit report: {escape(inputs.export_name)}</title>",
        f"<style>\n{_CSS}\n</style>",
        "</head>",
        "<body>",
        "<main>",
        "<h1>tagrule audit report</h1>",
        f'<p class="notice">{escape(SYNTHETIC_NOTICE)}</p>',
    ]
    for i, (title, body) in enumerate(sections, start=1):
        parts += [
            f'<section aria-labelledby="s{i}">',
            f'<h2 id="s{i}">{escape(title)}</h2>',
            body,
            "</section>",
        ]
    parts += ["</main>", "</body>", "</html>", ""]
    return "\n".join(parts).encode("utf-8")
