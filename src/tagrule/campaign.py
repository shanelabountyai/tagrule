"""Campaign pattern and proposal, PRD 5.1 (P1-P5)."""

from __future__ import annotations

from dataclasses import dataclass

from tagrule.match import CONFIDENCE_EXACT, Method, Proposal, edit_match
from tagrule.normalise import normalise
from tagrule.rules import Rules

REASON_ORDER = ["TOKEN_COUNT", "DATE", "REGION", "PRODUCT", "OBJECTIVE"]
_VOCAB_TOKENS = [("region", "REGION", 1), ("product", "PRODUCT", 2), ("objective", "OBJECTIVE", 3)]


@dataclass(frozen=True)
class CampaignResult:
    normalised: str
    reasons: list[str]
    proposal: Proposal


def _date_ok(token: str, rules: Rules) -> bool:
    if len(token) != 6 or not all("0" <= c <= "9" for c in token):
        return False
    year, month = int(token[:4]), int(token[4:])
    return rules.campaign.date.min_year <= year <= rules.campaign.date.max_year and 1 <= month <= 12


def pattern_reasons(normalised: str, rules: Rules) -> list[str]:
    tokens = normalised.split("_")
    if len(tokens) != 4:  # P1
        return ["TOKEN_COUNT"]
    reasons: list[str] = []
    if not _date_ok(tokens[0], rules):  # P2
        reasons.append("DATE")
    for name, reason, index in _VOCAB_TOKENS:  # P3-P5
        if tokens[index] not in rules.campaign_vocab(name):
            reasons.append(reason)
    return reasons


def check_campaign(raw: str, rules: Rules) -> CampaignResult:
    n = normalise(raw, "campaign")
    reasons = pattern_reasons(n, rules)
    if not reasons:
        method: Method = "EXACT" if raw == n else "NORMALISE"
        return CampaignResult(n, reasons, Proposal(n, method, CONFIDENCE_EXACT))
    if "TOKEN_COUNT" in reasons or "DATE" in reasons:
        return CampaignResult(n, reasons, Proposal(None, "UNMAPPED", 0))
    tokens = n.split("_")
    results: list[Proposal] = []
    for name, reason, index in _VOCAB_TOKENS:
        if reason in reasons:
            p = edit_match(tokens[index], rules.campaign_vocab(name))
            results.append(p)
            if p.value is not None:
                tokens[index] = p.value
    if any(p.method == "UNMAPPED" for p in results):
        return CampaignResult(n, reasons, Proposal(None, "UNMAPPED", 0))
    if any(p.method == "AMBIGUOUS" for p in results):
        return CampaignResult(n, reasons, Proposal(None, "AMBIGUOUS", 0))
    confidence = min(p.confidence for p in results)
    return CampaignResult(n, reasons, Proposal("_".join(tokens), "EDIT", confidence))
