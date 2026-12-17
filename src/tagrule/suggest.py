"""Suggestion step for groups with no deterministic proposal (D-017, D-061, PRD 9, TR-13).

The only model is FakeModel: a fixed template filled from the group and the rules. It reads no file,
environment variable or key and makes no network call. Its text is always labelled as fake and is shown
beside the deterministic proposal, never instead of it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from tagrule.audit import Group
from tagrule.campaign import pattern_reasons
from tagrule.normalise import normalise
from tagrule.report import GroupKey, mark_whitespace
from tagrule.rules import Rules

FAKE_LABEL = "fake model suggestion, not a real model"
ELIGIBLE_METHODS = ("AMBIGUOUS", "UNMAPPED")

_VOCAB = {"utm_source": ("source", "sources"), "utm_medium": ("medium", "mediums")}


class SuggestionModel(Protocol):
    name: str

    def suggest(self, group: Group, rules: Rules) -> str: ...


class FakeModel:
    """Deterministic stand-in for a model. Same group and rules, same text."""

    name = "fake"

    def suggest(self, group: Group, rules: Rules) -> str:
        return f"{FAKE_LABEL}: {self._body(group, rules)}"

    @staticmethod
    def _body(g: Group, rules: Rules) -> str:
        raw = "" if g.raw is None else mark_whitespace(g.raw)
        ambiguous = g.proposal.method == "AMBIGUOUS"
        if g.field == "key":
            if ambiguous:
                return f"'{raw}' is equally close to more than one known parameter; rename it by hand."
            return f"'{raw}' is not a known utm parameter; rename it to a known parameter or remove it."
        if g.slot in _VOCAB:
            noun, key = _VOCAB[g.slot]
            if ambiguous:
                return (
                    f"'{raw}' is equally close to more than one {noun}; add it to {key}.aliases"
                    " to say which one it means."
                )
            pairs = " and pairs" if g.slot == "utm_source" else ""
            return (
                f"'{raw}' is not in your taxonomy. If it is a real {noun}, add it to {key}.vocab{pairs};"
                f" if it is a misspelling, add it to {key}.aliases."
            )
        if g.slot == "utm_campaign":
            reasons = ", ".join(pattern_reasons(normalise(g.raw or "", "campaign"), rules))
            if ambiguous:
                return (
                    "a campaign token is equally close to more than one vocabulary entry"
                    f" ({reasons}); rename the campaign by hand."
                )
            pattern = "_".join(rules.campaign.tokens)
            return f"the campaign does not fit {pattern} ({reasons}); rename it by hand."
        return f"'{raw}' has characters outside a-z, 0-9 and '-'; rewrite it by hand."


MODELS: dict[str, Callable[[], SuggestionModel]] = {"fake": FakeModel}


def suggestions(groups: list[Group], rules: Rules, model: SuggestionModel) -> dict[GroupKey, str]:
    """One suggestion per AMBIGUOUS or UNMAPPED group, keyed by (slot, field, raw)."""
    return {
        (g.slot, g.field, g.raw): model.suggest(g, rules)
        for g in groups
        if g.proposal.method in ELIGIBLE_METHODS
    }
