"""Canonical-value matching, PRD 4.3 (M1-M3), with fixed confidence tiers (D-011)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from tagrule.distance import osa
from tagrule.normalise import Kind, normalise

Method = Literal["EXACT", "NORMALISE", "ALIAS", "EDIT", "AMBIGUOUS", "UNMAPPED", "NONE"]

CONFIDENCE_EXACT = 100
CONFIDENCE_ALIAS = 95
CONFIDENCE_EDIT = {1: 80, 2: 60}


@dataclass(frozen=True)
class Proposal:
    value: str | None
    method: Method
    confidence: int


NO_PROPOSAL = Proposal(None, "NONE", 0)


def max_distance(v: str) -> int:
    return 1 if len(v) <= 4 else 2


def edit_match(v: str, vocab: Sequence[str]) -> Proposal:
    """M3 on an already-normalised (or key-identity) value. Ties are never broken (D-012)."""
    if not vocab:
        return Proposal(None, "UNMAPPED", 0)
    distances = [(osa(v, entry), entry) for entry in vocab]
    best = min(d for d, _ in distances)
    if best > max_distance(v):
        return Proposal(None, "UNMAPPED", 0)
    nearest = [entry for d, entry in distances if d == best]
    if len(nearest) > 1:
        return Proposal(None, "AMBIGUOUS", 0)
    return Proposal(nearest[0], "EDIT", CONFIDENCE_EDIT[best])


def match(raw: str, vocab: Sequence[str], aliases: Mapping[str, str], kind: Kind = "token") -> Proposal:
    v = normalise(raw, kind)
    if v in vocab:  # M1
        return Proposal(v, "EXACT" if raw == v else "NORMALISE", CONFIDENCE_EXACT)
    if v in aliases:  # M2
        return Proposal(aliases[v], "ALIAS", CONFIDENCE_ALIAS)
    return edit_match(v, vocab)  # M3
