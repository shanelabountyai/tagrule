"""PRD section 12 worked examples E-01..E-56 (TR-02..TR-06). Read from fixtures; never edited to pass."""

from typing import Any

import pytest
import yaml

from conftest import GOLDEN_PATH, RULES_PATH
from tagrule.campaign import check_campaign
from tagrule.checks import Untagged, check_url
from tagrule.match import match
from tagrule.normalise import normalise
from tagrule.rules import Rules, load_rules
from tagrule.share import format_share, share_bps, tagged_share

GOLDEN: dict[str, list[dict[str, Any]]] = yaml.safe_load(GOLDEN_PATH.read_text(encoding="utf-8"))
RULES = load_rules(RULES_PATH)


def _ids(section: str) -> list[str]:
    return [case["id"] for case in GOLDEN[section]]


def test_golden_covers_e01_to_e56() -> None:
    ids = sorted(case["id"] for cases in GOLDEN.values() for case in cases)
    assert ids == [f"E-{n:02d}" for n in range(1, 57)]


@pytest.mark.parametrize("case", GOLDEN["normalise"], ids=_ids("normalise"))
def test_normalise(case: dict[str, Any]) -> None:
    assert normalise(case["input"], case["kind"]) == case["expected"]


def _vocab(rules: Rules, name: str) -> tuple[list[str], dict[str, str]]:
    if name == "sources":
        return rules.sources.vocab, rules.sources.aliases
    if name == "mediums":
        return rules.mediums.vocab, rules.mediums.aliases
    return rules.campaign_vocab(name), {}


@pytest.mark.parametrize("case", GOLDEN["match"], ids=_ids("match"))
def test_match(case: dict[str, Any]) -> None:
    vocab, aliases = _vocab(RULES, case["vocab"])
    p = match(case["input"], vocab, aliases)
    assert (p.value, p.method, p.confidence) == (case["value"], case["method"], case["confidence"])


@pytest.mark.parametrize("case", GOLDEN["campaign"], ids=_ids("campaign"))
def test_campaign(case: dict[str, Any]) -> None:
    result = check_campaign(case["input"], RULES)
    assert result.reasons == case["reasons"]
    p = result.proposal
    assert (p.value, p.method, p.confidence) == (case["value"], case["method"], case["confidence"])


@pytest.mark.parametrize("case", GOLDEN["check_url"], ids=_ids("check_url"))
def test_check_url(case: dict[str, Any]) -> None:
    result = check_url(case["url"], RULES)
    if case.get("untagged"):
        assert isinstance(result, Untagged)
        return
    assert not isinstance(result, Untagged)
    got = [
        {
            "slot": f.slot,
            "raw": f.raw,
            "codes": f.codes,
            "value": f.proposal.value,
            "method": f.proposal.method,
            "confidence": f.proposal.confidence,
            "detail": f.detail,
        }
        for f in result
    ]
    assert got == case["findings"]


@pytest.mark.parametrize("case", GOLDEN["share"], ids=_ids("share"))
def test_share(case: dict[str, Any]) -> None:
    if "rows" in case:
        rows = [(bool(t), bool(a), int(s)) for t, a, s in case["rows"]]
        assert tagged_share(rows) == (case["affected"], case["total"], case["untagged"])
    assert share_bps(case["affected"], case["total"]) == case["bps"]
    assert format_share(case["affected"], case["total"]) == case["text"]


@pytest.mark.parametrize("case", GOLDEN["check_url"], ids=_ids("check_url"))
def test_check_url_field(case: dict[str, Any]) -> None:
    # PRD 5: field is "pair" for the pair slot (T10), "key" for key:<raw> slots (T03), else "value".
    result = check_url(case["url"], RULES)
    if isinstance(result, Untagged):
        return
    for f in result:
        expected = "pair" if f.slot == "pair" else "key" if f.slot.startswith("key:") else "value"
        assert f.field == expected
