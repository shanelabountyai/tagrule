"""Recall of the audit against the synthetic answer key (PRD 8, TR-11, D-046). A measurement, not a claim."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tagrule.audit import ExportRow
from tagrule.build import Brief
from tagrule.checks import Finding, Untagged, check_url
from tagrule.csvio import InputError, read_csv
from tagrule.rules import Rules

ANSWER_HEADER = ["row_id", "defect", "slot"]
CLEAN = "clean"
# PRD 8 names and expected codes. "slot" means the answer key's slot.
DEFECTS: dict[str, tuple[str, str]] = {
    "D1": ("casing drift", "T04"),
    "D2": ("whitespace", "T05"),
    "D3": ("separator", "T06"),
    "D4": ("typo", "T08 or T11"),
    "D5": ("alias", "T09"),
    "D6": ("unknown source", "T08"),
    "D7": ("missing param", "T01"),
    "D8": ("param-name typo", "T03 + T01"),
    "D9": ("duplicate param", "T02"),
    "D10": ("pair violation", "T10"),
    "D11": ("campaign date", "T11 DATE"),
    "D12": ("untagged", "UNTAGGED"),
}
WITH_PROPOSAL = {"D1", "D2", "D3", "D4", "D5", "D8", "D9"}  # D-046

AnswerRow = tuple[str, str, str]  # row_id, defect, slot


@dataclass(frozen=True)
class RecallLine:
    defect: str
    total: int
    flagged: int
    proposals: int | None  # None: no proposal by design for this defect type

    def text(self) -> str:
        if self.defect == CLEAN:
            return f"clean: {self.flagged} of {self.total} rows with no finding"
        name, codes = DEFECTS[self.defect]
        line = f"{self.defect} {name}: {self.flagged} of {self.total} rows flagged with {codes}"
        if self.proposals is None:
            return line + "; no proposal by design"
        return line + f"; {self.proposals} of {self.total} proposals equal the original value"


def load_answer_key(path: Path) -> list[AnswerRow]:
    rows: list[AnswerRow] = []
    for line, (row_id, defect, slot) in read_csv(path, ANSWER_HEADER):
        if defect not in DEFECTS and defect != CLEAN:
            raise InputError(f"{path}: line {line}: unknown defect {defect!r}")
        rows.append((row_id, defect, slot))
    return rows


def _on(findings: list[Finding], slot: str, code: str) -> Finding | None:
    return next((f for f in findings if f.slot == slot and code in f.codes), None)


def _judge(
    defect: str, slot: str, result: Untagged | list[Finding], original: dict[str, str]
) -> tuple[bool, bool]:
    """(flagged with the expected code, proposal equals the original value) for one row (D-046)."""
    if defect == "D12":
        return isinstance(result, Untagged), False
    if isinstance(result, Untagged):
        return False, False
    if defect == "D8":
        missing = _on(result, slot, "T01")
        key = next((f for f in result if f.field == "key" and "T03" in f.codes), None)
        return missing is not None and key is not None, key is not None and key.proposal.value == slot
    code = DEFECTS[defect][1].split()[0]
    if defect == "D4":
        code = "T11" if slot == "utm_campaign" else "T08"
    f = _on(result, slot, code)
    if f is None:
        return False, False
    if defect == "D11":
        return "DATE" in f.detail, False
    return True, f.proposal.value == original.get(slot)


def recall(
    key: list[AnswerRow], export: list[ExportRow], briefs: list[Brief], rules: Rules
) -> list[RecallLine]:
    if [r[0] for r in key] != [r.row_id for r in export]:
        raise InputError("answer key and export row ids do not line up")
    if not briefs:
        raise InputError("no briefs")
    totals: dict[str, list[int]] = {d: [0, 0, 0] for d in [*DEFECTS, CLEAN]}
    for i, ((_, defect, slot), row) in enumerate(zip(key, export, strict=True)):
        result = check_url(row.url, rules)
        t = totals[defect]
        t[0] += 1
        if defect == CLEAN:
            t[1] += int(isinstance(result, list) and result == [])
            continue
        original = briefs[i % len(briefs)].values()  # PRD 8: row i uses brief i mod 24
        flagged, proposal_ok = _judge(defect, slot, result, original)
        t[1] += int(flagged)
        t[2] += int(proposal_ok)
    return [RecallLine(d, t[0], t[1], t[2] if d in WITH_PROPOSAL else None) for d, t in totals.items()]
