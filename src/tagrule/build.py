"""Link builder, PRD section 7: brief rows in, compliant tagged URLs (or refusals with codes) out."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from tagrule.checks import Finding, check_params
from tagrule.csvio import InputError, read_csv, write_csv
from tagrule.match import CONFIDENCE_ALIAS
from tagrule.normalise import normalise
from tagrule.query import QueryParam, is_tagged, parse_query
from tagrule.rules import Rules

BRIEF_HEADER = [
    "brief_id",
    "base_url",
    "source",
    "medium",
    "date",
    "region",
    "product",
    "objective",
    "content",
    "term",
]
LINKS_HEADER = ["brief_id", "status", "url", "codes"]
B01 = "B01"  # BASE_HAS_UTM
FIX_THRESHOLD = CONFIDENCE_ALIAS  # D-016: only NORMALISE (100) and ALIAS (95) are applied by --fix

Status = Literal["OK", "REFUSED"]


@dataclass(frozen=True)
class Brief:
    brief_id: str
    base_url: str
    source: str
    medium: str
    date: str
    region: str
    product: str
    objective: str
    content: str
    term: str

    def values(self) -> dict[str, str]:
        """Param name -> raw value, in PRD 7 order; the campaign is joined with '_'."""
        campaign = "_".join([self.date, self.region, self.product, self.objective])
        return {
            "utm_source": self.source,
            "utm_medium": self.medium,
            "utm_campaign": campaign,
            "utm_content": self.content,
            "utm_term": self.term,
        }


@dataclass(frozen=True)
class LinkResult:
    brief_id: str
    status: Status
    url: str
    codes: list[str]


def _params(values: dict[str, str], rules: Rules) -> list[QueryParam]:
    """Required params always; an optional one only when it does not normalise to empty (D-034)."""
    params: list[QueryParam] = []
    for name, value in values.items():
        if name in rules.params.required or normalise(value, "token") != "":
            params.append(QueryParam(raw_key=name, identity=name, value=value))
    return params


def assemble_url(base: str, pairs: list[tuple[str, str]]) -> str:
    """PRD 7: '?' if the base has none, else '&' (nothing if it ends with '?' or '&'); before any '#'."""
    query = "&".join(f"{k}={v}" for k, v in pairs)
    head, hash_mark, fragment = base.partition("#")
    if "?" not in head:
        head = f"{head}?{query}"
    elif head.endswith(("?", "&")):
        head = f"{head}{query}"
    else:
        head = f"{head}&{query}"
    return head + hash_mark + fragment


def _codes(findings: list[Finding], base_has_utm: bool) -> list[str]:
    codes = {c for f in findings for c in f.codes}
    if base_has_utm:
        codes.add(B01)
    return sorted(codes)


def _campaign_fields_are_tokens(brief: Brief) -> bool:
    """D-049: --fix may rewrite the campaign only if each of the four brief fields is one non-empty token,
    so a fix can never hide an empty field or move a token from one field to another."""
    fields = [brief.date, brief.region, brief.product, brief.objective]
    return all(len(n) > 0 and "_" not in n for n in (normalise(v, "campaign") for v in fields))


def build_link(brief: Brief, rules: Rules, fix: bool = False) -> LinkResult:
    base_has_utm = is_tagged(parse_query(brief.base_url))
    values = brief.values()
    findings = check_params(_params(values, rules), rules)
    if fix and findings:
        fixable_campaign = _campaign_fields_are_tokens(brief)
        for f in findings:
            p = f.proposal
            if f.slot == "utm_campaign" and not fixable_campaign:
                continue
            if f.field == "value" and p.value is not None and p.confidence >= FIX_THRESHOLD:
                values[f.slot] = p.value
        findings = check_params(_params(values, rules), rules)  # T10 is evaluated after fixes
    codes = _codes(findings, base_has_utm)
    if codes:
        return LinkResult(brief.brief_id, "REFUSED", "", codes)
    pairs = [(p.raw_key, p.value) for p in _params(values, rules)]
    return LinkResult(brief.brief_id, "OK", assemble_url(brief.base_url, pairs), [])


def load_briefs(path: Path) -> list[Brief]:
    """PRD 3.2 contract; any break raises InputError naming the line or brief (D-042)."""
    briefs: list[Brief] = []
    seen: set[str] = set()
    for line, fields in read_csv(path, BRIEF_HEADER):
        row = dict(zip(BRIEF_HEADER, fields, strict=True))
        for required in ("brief_id", "base_url"):
            if row[required].strip() == "":
                raise InputError(f"{path}: line {line}: {required} is empty")
        if row["brief_id"] in seen:
            raise InputError(f"{path}: line {line}: duplicate brief_id {row['brief_id']!r}")
        seen.add(row["brief_id"])
        briefs.append(Brief(**row))
    return briefs


def write_links(path: Path, results: list[LinkResult]) -> None:
    write_csv(path, LINKS_HEADER, ([r.brief_id, r.status, r.url, ";".join(r.codes)] for r in results))
