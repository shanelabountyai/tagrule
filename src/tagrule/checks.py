"""URL checks T01-T11, PRD section 5. Pure: rules and a URL in, findings out."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field
from itertools import pairwise
from typing import Literal

from tagrule.campaign import check_campaign
from tagrule.match import CONFIDENCE_EXACT, NO_PROPOSAL, Proposal, edit_match, match
from tagrule.normalise import CANONICAL_SEPARATOR, WHITESPACE, Kind, normalise, passes_charset
from tagrule.query import QueryParam, ascii_lower, is_tagged, parse_query
from tagrule.rules import Rules

Field = Literal["value", "key", "pair"]
T06_SEPARATORS = "_-./"

CODE_NAMES = {
    "T01": "MISSING",
    "T02": "DUPLICATE",
    "T03": "PARAM_NAME",
    "T04": "CASING",
    "T05": "WHITESPACE",
    "T06": "SEPARATOR",
    "T07": "CHARSET",
    "T08": "UNKNOWN_VALUE",
    "T09": "ALIAS",
    "T10": "PAIR",
    "T11": "CAMPAIGN_PATTERN",
}


@dataclass(frozen=True)
class Finding:
    slot: str
    field: Field
    raw: str | None
    codes: list[str]
    proposal: Proposal
    detail: list[str] = dc_field(default_factory=list)


@dataclass(frozen=True)
class Untagged:
    """Q5: no key identity starts with 'utm'. No checks run (D-014)."""


def has_separator_problem(value: str, kind: Kind) -> bool:
    """T06 on s = the value after N1 and N2."""
    s = ascii_lower(value.strip(WHITESPACE))
    if not s:
        return False
    canonical = CANONICAL_SEPARATOR[kind]
    if any(c in T06_SEPARATORS and c != canonical for c in s):
        return True
    if any(a in T06_SEPARATORS and b in T06_SEPARATORS for a, b in pairwise(s)):
        return True
    return s[0] in T06_SEPARATORS or s[-1] in T06_SEPARATORS


def _key_findings(params: list[QueryParam], rules: Rules) -> list[Finding]:
    known = rules.known_params
    findings: list[Finding] = []
    for p in params:
        if not p.identity.startswith("utm") or p.raw_key in known:
            continue
        if p.identity in known:
            proposal = Proposal(p.identity, "NORMALISE", CONFIDENCE_EXACT)
        else:
            proposal = edit_match(p.identity, known)
        findings.append(Finding(f"key:{p.raw_key}", "key", p.raw_key, ["T03"], proposal))
    return findings


def _value_finding(
    name: str, occurrences: list[QueryParam], rules: Rules
) -> tuple[Finding | None, str | None]:
    """Return the finding for one known param (or None) and its resolved canonical value."""
    required = name in rules.params.required
    if not occurrences:
        return (Finding(name, "value", None, ["T01"], NO_PROPOSAL) if required else None), None
    first = occurrences[0].value
    others = [o.value for o in occurrences[1:]]
    codes: list[str] = ["T02"] if others else []
    kind: Kind = "campaign" if name == "utm_campaign" else "token"
    n = normalise(first, kind)
    if n == "":
        if required:
            codes.insert(0, "T01")
        return (Finding(name, "value", first, codes, NO_PROPOSAL, others) if codes else None), None

    if any("A" <= c <= "Z" for c in first):
        codes.append("T04")
    if any(c in WHITESPACE for c in first):
        codes.append("T05")
    if has_separator_problem(first, kind):
        codes.append("T06")
    if not passes_charset(n, kind):
        codes.append("T07")

    detail: list[str] = []
    resolved: str | None = None
    if name in ("utm_source", "utm_medium"):
        voc = rules.sources if name == "utm_source" else rules.mediums
        proposal = match(first, voc.vocab, voc.aliases)
        if n in voc.vocab:
            resolved = n
        elif n in voc.aliases:
            resolved = voc.aliases[n]
            codes.append("T09")
        else:
            codes.append("T08")
    elif name == "utm_campaign":
        result = check_campaign(first, rules)
        proposal = result.proposal
        if result.reasons:
            codes.append("T11")
            detail.extend(result.reasons)
    elif passes_charset(n, kind):
        proposal = Proposal(n, "EXACT" if first == n else "NORMALISE", CONFIDENCE_EXACT)
    else:
        proposal = Proposal(None, "UNMAPPED", 0)

    detail.extend(others)
    codes.sort()
    if not codes:
        return None, resolved
    return Finding(name, "value", first, codes, proposal, detail), resolved


def check_url(url: str, rules: Rules) -> Untagged | list[Finding]:
    params = parse_query(url)
    if not is_tagged(params):
        return Untagged()
    return check_params(params, rules)


def check_params(params: list[QueryParam], rules: Rules) -> list[Finding]:
    """T01-T11 on already-decoded params (used by check_url and by the link builder, PRD 7)."""
    findings: list[Finding] = []
    resolved: dict[str, str | None] = {}
    for name in rules.known_params:
        occurrences = [p for p in params if p.identity == name]
        finding, resolved[name] = _value_finding(name, occurrences, rules)
        if finding is not None:
            findings.append(finding)
    source, medium = resolved.get("utm_source"), resolved.get("utm_medium")
    if source is not None and medium is not None and medium not in rules.pairs.get(source, []):
        findings.append(Finding("pair", "pair", f"{source}/{medium}", ["T10"], NO_PROPOSAL))
    findings.extend(_key_findings(params, rules))
    return findings
