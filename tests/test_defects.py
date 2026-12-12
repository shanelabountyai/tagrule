"""Five-lens review 2026-12-12: check_url cases for every PRD section 8 defect type (D1-D12), T11 end to
end, the T01 / T06 / content / term branches, D-026/D-034 and D-029.

Every expected value is derived from the PRD rules in the comment beside it, not copied from code output.
U = https://shop.example.com/p ; CAMP = 202611_na_atlas_leadgen.
"""

from typing import Any

import pytest

from tagrule.checks import Untagged, check_url
from tagrule.rules import Rules

U = "https://shop.example.com/p?"
CAMP = "202611_na_atlas_leadgen"
BASE = f"utm_source=google&utm_medium=cpc&utm_campaign={CAMP}"


def f(
    slot: str,
    field: str,
    raw: str | None,
    codes: list[str],
    value: str | None,
    method: str,
    confidence: int,
    detail: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "slot": slot,
        "field": field,
        "raw": raw,
        "codes": codes,
        "value": value,
        "method": method,
        "confidence": confidence,
        "detail": detail or [],
    }


CASES: list[tuple[str, str, list[dict[str, Any]]]] = [
    # D1 casing on medium: CPC -> N2 cpc, in vocab, raw differs -> NORMALISE 100; google/cpc allowed.
    (
        "D1-medium",
        f"utm_source=google&utm_medium=CPC&utm_campaign={CAMP}",
        [f("utm_medium", "value", "CPC", ["T04"], "cpc", "NORMALISE", 100)],
    ),
    # D2 '+' replacing a separator: Q3 '+' -> space; T05; space is not in _-./ so no T06.
    (
        "D2-plus-medium",
        f"utm_source=linkedin&utm_medium=paid+social&utm_campaign={CAMP}",
        [f("utm_medium", "value", "paid social", ["T05"], "paid-social", "NORMALISE", 100)],
    ),
    # D2 trailing %20: T05; N1 trims -> google in vocab.
    (
        "D2-trailing-space",
        f"utm_source=google%20&utm_medium=cpc&utm_campaign={CAMP}",
        [f("utm_source", "value", "google ", ["T05"], "google", "NORMALISE", 100)],
    ),
    # D2 on campaign: '+' -> space; T05; only canonical '_' remains in s, so no T06; N3 -> CAMP, valid.
    (
        "D2-plus-campaign",
        "utm_source=google&utm_medium=cpc&utm_campaign=202611+na_atlas_leadgen",
        [f("utm_campaign", "value", "202611 na_atlas_leadgen", ["T05"], CAMP, "NORMALISE", 100)],
    ),
    # D3 separator on campaign: '.', '-', '/' are not '_' -> T06; N3 restores '_' -> pattern passes, no T11.
    (
        "D3-dot",
        "utm_source=google&utm_medium=cpc&utm_campaign=202611.na.atlas.leadgen",
        [f("utm_campaign", "value", "202611.na.atlas.leadgen", ["T06"], CAMP, "NORMALISE", 100)],
    ),
    (
        "D3-hyphen",
        "utm_source=google&utm_medium=cpc&utm_campaign=202611-na-atlas-leadgen",
        [f("utm_campaign", "value", "202611-na-atlas-leadgen", ["T06"], CAMP, "NORMALISE", 100)],
    ),
    (
        "D3-slash",
        "utm_source=google&utm_medium=cpc&utm_campaign=202611/na/atlas/leadgen",
        [f("utm_campaign", "value", "202611/na/atlas/leadgen", ["T06"], CAMP, "NORMALISE", 100)],
    ),
    # D4 source typo: d(gogle, google)=1, len 5 -> max 2, unique -> EDIT 80; EDIT does not resolve -> no T10.
    (
        "D4-source",
        f"utm_source=gogle&utm_medium=cpc&utm_campaign={CAMP}",
        [f("utm_source", "value", "gogle", ["T08"], "google", "EDIT", 80)],
    ),
    # D4 medium typo: d(cpcc, cpc)=1, len 4 -> max 1; every other medium is >1 away -> EDIT 80.
    (
        "D4-medium",
        f"utm_source=google&utm_medium=cpcc&utm_campaign={CAMP}",
        [f("utm_medium", "value", "cpcc", ["T08"], "cpc", "EDIT", 80)],
    ),
    # D4 campaign token typo through check_url: as E-29 -> T11 PRODUCT, EDIT 80.
    (
        "D4-campaign",
        "utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlass_leadgen",
        [f("utm_campaign", "value", "202611_na_atlass_leadgen", ["T11"], CAMP, "EDIT", 80, ["PRODUCT"])],
    ),
    # D7 missing source / campaign: T01, raw absent, NONE 0; source missing so no T10.
    (
        "D7-source",
        f"utm_medium=cpc&utm_campaign={CAMP}",
        [f("utm_source", "value", None, ["T01"], None, "NONE", 0)],
    ),
    (
        "D7-campaign",
        "utm_source=google&utm_medium=cpc",
        [f("utm_campaign", "value", None, ["T01"], None, "NONE", 0)],
    ),
    # D8 key typos: OSA transposition ru<->ur and iu<->ui cost 1; len 10 -> max 2; unique -> EDIT 80.
    # The value is not used, so the param is T01; the value finding comes before key findings (4.4).
    (
        "D8-soruce",
        f"utm_soruce=google&utm_medium=cpc&utm_campaign={CAMP}",
        [
            f("utm_source", "value", None, ["T01"], None, "NONE", 0),
            f("key:utm_soruce", "key", "utm_soruce", ["T03"], "utm_source", "EDIT", 80),
        ],
    ),
    (
        "D8-meduim",
        f"utm_source=google&utm_meduim=cpc&utm_campaign={CAMP}",
        [
            f("utm_medium", "value", None, ["T01"], None, "NONE", 0),
            f("key:utm_meduim", "key", "utm_meduim", ["T03"], "utm_medium", "EDIT", 80),
        ],
    ),
    # D9 with T03 (PRD T03 text): first key in URL order is used (google, clean -> EXACT 100), T02 detail
    # [bing]; the non-exact key also gets its own T03 with the known name, NORMALISE 100.
    (
        "D9-with-T03",
        f"UTM_Source=google&utm_source=bing&utm_medium=cpc&utm_campaign={CAMP}",
        [
            f("utm_source", "value", "google", ["T02"], "google", "EXACT", 100, ["bing"]),
            f("key:UTM_Source", "key", "UTM_Source", ["T03"], "utm_source", "NORMALISE", 100),
        ],
    ),
    # D10 with an alias-resolved source: fb -> facebook (T09, ALIAS 95); facebook does not allow cpc -> T10
    # with raw of the resolved values.
    (
        "D10-alias",
        f"utm_source=fb&utm_medium=cpc&utm_campaign={CAMP}",
        [
            f("utm_source", "value", "fb", ["T09"], "facebook", "ALIAS", 95),
            f("pair", "pair", "facebook/cpc", ["T10"], None, "NONE", 0),
        ],
    ),
    # D11 campaign date: month 13 / year 2019 -> P2 DATE -> UNMAPPED 0.
    (
        "D11-month",
        "utm_source=google&utm_medium=cpc&utm_campaign=202613_na_atlas_leadgen",
        [f("utm_campaign", "value", "202613_na_atlas_leadgen", ["T11"], None, "UNMAPPED", 0, ["DATE"])],
    ),
    (
        "D11-year",
        "utm_source=google&utm_medium=cpc&utm_campaign=201912_na_atlas_leadgen",
        [f("utm_campaign", "value", "201912_na_atlas_leadgen", ["T11"], None, "UNMAPPED", 0, ["DATE"])],
    ),
    # T01 'no other value check runs': whitespace-only and separator-only normalise to "" -> T01 only.
    (
        "T01-whitespace-only",
        f"utm_source=google&utm_medium=%20%20&utm_campaign={CAMP}",
        [f("utm_medium", "value", "  ", ["T01"], None, "NONE", 0)],
    ),
    (
        "T01-separators-only",
        f"utm_source=google&utm_medium=--&utm_campaign={CAMP}",
        [f("utm_medium", "value", "--", ["T01"], None, "NONE", 0)],
    ),
    # T01 with T02: the first value is empty -> T01; a later key -> T02 with detail [cpc]; codes ascending.
    (
        "T01-with-T02",
        f"utm_source=google&utm_medium=&utm_medium=cpc&utm_campaign={CAMP}",
        [f("utm_medium", "value", "", ["T01", "T02"], None, "NONE", 0, ["cpc"])],
    ),
    # T06 leading separator and adjacent separators; linkedin/paid-social allowed.
    (
        "T06-leading-adjacent",
        f"utm_source=-linkedin&utm_medium=paid--social&utm_campaign={CAMP}",
        [
            f("utm_source", "value", "-linkedin", ["T06"], "linkedin", "NORMALISE", 100),
            f("utm_medium", "value", "paid--social", ["T06"], "paid-social", "NORMALISE", 100),
        ],
    ),
    # Content: café fails the token charset -> T07; proposal none, UNMAPPED 0 (PRD 5).
    (
        "content-T07",
        f"{BASE}&utm_content=caf%C3%A9",
        [f("utm_content", "value", "café", ["T07"], None, "UNMAPPED", 0)],
    ),
    # Term: '+' -> space (T05), S and S capital (T04); normalised spring-sale passes the charset.
    (
        "term-T04-T05",
        f"{BASE}&utm_term=Spring+Sale",
        [f("utm_term", "value", "Spring Sale", ["T04", "T05"], "spring-sale", "NORMALISE", 100)],
    ),
    # D-026 / D-034: an optional value that normalises to "" gets no finding.
    ("D-026-empty-content", f"{BASE}&utm_content=", []),
    ("D-034-space-term", f"{BASE}&utm_term=%20", []),
    ("D-034-separators-content", f"{BASE}&utm_content=--", []),
    # D-034: duplicated empty optional -> T02 only, proposal none, NONE 0, detail [x].
    (
        "D-034-dup-empty-content",
        f"{BASE}&utm_content=&utm_content=x",
        [f("utm_content", "value", "", ["T02"], None, "NONE", 0, ["x"])],
    ),
    # D-029: GA4 params are known, so a correct key is clean.
    ("D-029-utm-id", f"{BASE}&utm_id=123", []),
    # D-029: the value is checked like content: G, A capital (T04); space (T05); google-ads passes.
    (
        "D-029-source-platform",
        f"{BASE}&utm_source_platform=Google%20Ads",
        [f("utm_source_platform", "value", "Google Ads", ["T04", "T05"], "google-ads", "NORMALISE", 100)],
    ),
    # D-029 slot order: utm_content before utm_id whatever the URL order.
    (
        "D-029-slot-order",
        f"{BASE}&utm_id=A1&utm_content=Hero",
        [
            f("utm_content", "value", "Hero", ["T04"], "hero", "NORMALISE", 100),
            f("utm_id", "value", "A1", ["T04"], "a1", "NORMALISE", 100),
        ],
    ),
    # An unknown utm key is still T03; M3 on identity utm_foo (len 7 -> max 2): nearest known names
    # utm_id and utm_term are 3 and 4 away -> UNMAPPED 0.
    (
        "T03-unknown-key",
        f"{BASE}&utm_foo=x",
        [f("key:utm_foo", "key", "utm_foo", ["T03"], None, "UNMAPPED", 0)],
    ),
]


@pytest.mark.parametrize(("case_id", "query", "expected"), CASES, ids=[c[0] for c in CASES])
def test_check_url_defects(rules: Rules, case_id: str, query: str, expected: list[dict[str, Any]]) -> None:
    result = check_url(U + query, rules)
    assert not isinstance(result, Untagged), case_id
    got = [
        f(
            x.slot,
            x.field,
            x.raw,
            x.codes,
            x.proposal.value,
            x.proposal.method,
            x.proposal.confidence,
            x.detail,
        )
        for x in result
    ]
    assert got == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://shop.example.com/p",  # D12: no query at all
        "https://shop.example.com/p?gclid=abc",  # click ID only: still untagged (D-014)
        "https://shop.example.com/p#x?utm_source=google",  # Q1: '?' inside the fragment does not count
    ],
)
def test_untagged(rules: Rules, url: str) -> None:
    assert isinstance(check_url(url, rules), Untagged)
