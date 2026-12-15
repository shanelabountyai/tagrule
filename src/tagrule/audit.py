"""Audit of an analytics/landing-page export: PRD 3.4, 3.5, 6 and 9.5. Pure apart from the loaders."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from tagrule.campaign import pattern_reasons
from tagrule.checks import CODE_NAMES, Finding, check_params
from tagrule.csvio import InputError, csv_bytes, read_csv
from tagrule.match import Proposal
from tagrule.normalise import Kind, normalise, passes_charset
from tagrule.query import is_tagged, parse_query
from tagrule.rules import Rules
from tagrule.share import format_share

EXPORT_HEADER = ["row_id", "date", "landing_page_url", "sessions"]
FIXES_HEADER = ["slot", "field", "raw", "proposed", "method", "confidence", "codes", "rows", "sessions"]
ABSENT = "(absent)"  # D-044: how an absent value prints, as in check-url
_DIGITS = re.compile(r"[0-9]+")


@dataclass(frozen=True)
class ExportRow:
    row_id: str
    date: str  # carried, not checked (PRD 3.4, D-043)
    url: str
    sessions: int


@dataclass(frozen=True)
class Group:
    """One fixes.csv line: a distinct (slot, field, raw) with at least one finding (PRD 3.5)."""

    slot: str
    field: str
    raw: str | None
    proposal: Proposal
    codes: list[str]
    rows: int
    sessions: int


@dataclass(frozen=True)
class Cluster:
    """PRD 9.5: distinct raw values of one slot that normalise to the same valid value."""

    slot: str
    value: str
    members: list[str]
    non_canonical: int


@dataclass(frozen=True)
class AuditResult:
    affected_sessions: int
    tagged_sessions: int
    untagged_sessions: int
    affected_rows: int
    tagged_rows: int
    untagged_rows: int
    code_table: list[tuple[str, int, int]]  # code, rows, sessions
    groups: list[Group]
    clusters: list[Cluster]

    @property
    def headline(self) -> str:
        return format_share(self.affected_sessions, self.tagged_sessions)


# D-071: a cap keeps every count and sum far below Python's 4300-digit int/str conversion limit.
MAX_SESSIONS_DIGITS = 18


def load_export(path: Path) -> list[ExportRow]:
    """PRD 3.4 contract; a break stops the run with the line and row id (D-043)."""
    rows: list[ExportRow] = []
    seen: set[str] = set()
    for line, (row_id, date, url, sessions) in read_csv(path, EXPORT_HEADER):
        where = f"{path}: line {line}: row {row_id}"
        if row_id.strip() == "":
            raise InputError(f"{path}: line {line}: row_id is empty")
        if row_id in seen:
            raise InputError(f"{path}: line {line}: duplicate row_id {row_id!r}")
        seen.add(row_id)
        if not _DIGITS.fullmatch(sessions):
            raise InputError(f"{where}: sessions must be a non-negative integer, got {sessions!r}")
        if len(sessions) > MAX_SESSIONS_DIGITS:
            raise InputError(f"{where}: sessions must have at most {MAX_SESSIONS_DIGITS} digits")
        rows.append(ExportRow(row_id, date, url, int(sessions)))
    return rows


def _kind(slot: str) -> Kind:
    return "campaign" if slot == "utm_campaign" else "token"


def _valid(slot: str, n: str, rules: Rules) -> bool:
    """PRD 9.5: charset passes and, for source/medium/campaign, vocab or pattern passes."""
    if n == "" or not passes_charset(n, _kind(slot)):
        return False
    if slot == "utm_source":
        return n in rules.sources.vocab
    if slot == "utm_medium":
        return n in rules.mediums.vocab
    if slot == "utm_campaign":
        return pattern_reasons(n, rules) == []
    return True


def variant_clusters(values: dict[str, set[str]], rules: Rules) -> list[Cluster]:
    clusters: list[Cluster] = []
    for slot in rules.known_params:
        by_value: dict[str, list[str]] = {}
        for raw in values.get(slot, set()):
            n = normalise(raw, _kind(slot))
            if _valid(slot, n, rules):
                by_value.setdefault(n, []).append(raw)
        for value in sorted(by_value):
            members = sorted(by_value[value])
            if len(members) >= 2:
                clusters.append(Cluster(slot, value, members, sum(m != value for m in members)))
    return clusters


def _slot_rank(slot: str, rules: Rules) -> int:
    known = rules.known_params
    if slot in known:
        return known.index(slot)
    return len(known) if slot == "pair" else len(known) + 1


def audit(rows: list[ExportRow], rules: Rules) -> AuditResult:
    tagged_sessions = untagged_sessions = affected_sessions = 0
    tagged_rows = untagged_rows = affected_rows = 0
    code_rows: dict[str, set[str]] = {c: set() for c in CODE_NAMES}
    code_sessions: dict[str, int] = dict.fromkeys(CODE_NAMES, 0)
    groups: dict[tuple[str, str, str | None], tuple[Proposal, set[str], set[str], int]] = {}
    values: dict[str, set[str]] = {}

    for row in rows:
        params = parse_query(row.url)
        if not is_tagged(params):
            untagged_rows += 1
            untagged_sessions += row.sessions
            continue
        tagged_rows += 1
        tagged_sessions += row.sessions
        for name in rules.known_params:
            first = next((p.value for p in params if p.identity == name), None)
            if first is not None:
                values.setdefault(name, set()).add(first)
        findings: list[Finding] = check_params(params, rules)
        if not findings:
            continue
        affected_rows += 1
        affected_sessions += row.sessions
        for code in sorted({c for f in findings for c in f.codes}):
            code_rows[code].add(row.row_id)
            code_sessions[code] += row.sessions
        counted: set[tuple[str, str, str | None]] = set()
        for f in findings:
            key = (f.slot, f.field, f.raw)
            proposal, codes, row_ids, sessions = groups.get(key, (f.proposal, set(), set(), 0))
            if proposal != f.proposal:  # proposals depend only on slot and raw (D-044)
                raise AssertionError(f"inconsistent proposal for {key}")
            codes.update(f.codes)
            if key not in counted:  # a repeated key in one URL counts the row once (D-044)
                row_ids.add(row.row_id)
                sessions += row.sessions
                counted.add(key)
            groups[key] = (proposal, codes, row_ids, sessions)

    ordered = sorted(
        (
            Group(slot, field, raw, proposal, sorted(codes), len(row_ids), sessions)
            for (slot, field, raw), (proposal, codes, row_ids, sessions) in groups.items()
        ),
        key=lambda g: (
            -g.sessions,
            _slot_rank(g.slot, rules),
            (0, "") if g.raw is None else (1, g.raw),
        ),
    )
    table = [(c, len(code_rows[c]), code_sessions[c]) for c in CODE_NAMES]
    return AuditResult(
        affected_sessions,
        tagged_sessions,
        untagged_sessions,
        affected_rows,
        tagged_rows,
        untagged_rows,
        table,
        ordered,
        variant_clusters(values, rules),
    )


def fixes_csv(groups: list[Group]) -> bytes:
    return csv_bytes(
        FIXES_HEADER,
        (
            [
                g.slot,
                g.field,
                ABSENT if g.raw is None else g.raw,
                "" if g.proposal.value is None else g.proposal.value,
                g.proposal.method,
                str(g.proposal.confidence),
                ";".join(g.codes),
                str(g.rows),
                str(g.sessions),
            ]
            for g in groups
        ),
    )


def summary_lines(result: AuditResult, export: str, rules_hash: str, fixes_path: str) -> list[str]:
    """Plain-text summary until the Phase 3 report (D-045). Every number is computed from the inputs."""
    lines = [
        f"tagrule audit of {export} (synthetic data in this repository; nothing is sent anywhere)",
        f"rules hash: {rules_hash}",
        f"affected: {result.headline}",
        f"affected rows: {result.affected_rows} of {result.tagged_rows} tagged rows",
        f"untagged: {result.untagged_sessions} sessions in {result.untagged_rows} rows (not in the share)",
        "",
        "code name             rows sessions",
    ]
    lines += [f"{c} {CODE_NAMES[c]:<16} {r:>4} {s:>8}" for c, r, s in result.code_table]
    lines += [
        "",
        f"fixes: {len(result.groups)} lines -> {fixes_path}",
        "  a row can be in several lines, so line sessions do not add up to the headline",
        f"variant clusters: {len(result.clusters)}",
    ]
    for c in result.clusters:
        members = ", ".join(repr(m) for m in c.members)
        lines.append(
            f"  {c.slot} {c.value}: {len(c.members)} raw values, {c.non_canonical} non-canonical: {members}"
        )
    lines.append("confidence is a fixed tier by method, not measured precision")
    return lines
