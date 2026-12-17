"""--suggest fake (D-017, D-061, TR-13): fake model only, labelled, deterministic proposals unchanged."""

import re

from conftest import ROOT
from tagrule.audit import ExportRow, Group, audit
from tagrule.match import Proposal
from tagrule.report import ReportInputs, render_report
from tagrule.rules import Rules
from tagrule.suggest import ELIGIBLE_METHODS, FAKE_LABEL, MODELS, FakeModel, SuggestionModel, suggestions

U = "https://shop.example.com/p?"
CAMP = "202611_na_atlas_leadgen"
INPUTS = ReportInputs("export.csv", "0" * 64, "taxonomy.yaml", "f" * 64, "0.1.0")


def rows(*urls: str) -> list[ExportRow]:
    return [ExportRow(f"a{i + 1}", "2026-11-01", url, 10 - i) for i, url in enumerate(urls)]


def mixed(rules: Rules) -> dict[tuple[str, str, str | None], str]:
    # podcast: source UNMAPPED (E-17 style). 202611_an_atlas_leadgen: campaign AMBIGUOUS (E-30).
    # 202613_…: campaign UNMAPPED with DATE. utm_zzzzzz: key, UNMAPPED. Café: content, T07, UNMAPPED.
    # Google: NORMALISE (not eligible). medium missing: NONE (not eligible).
    result = audit(
        rows(
            f"{U}utm_source=podcast&utm_medium=cpc&utm_campaign={CAMP}",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202611_an_atlas_leadgen",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202613_na_atlas_leadgen",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign={CAMP}&utm_zzzzzz=1",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign={CAMP}&utm_content=caf%C3%A9",
            f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}",
            f"{U}utm_source=google&utm_campaign={CAMP}",
        ),
        rules,
    )
    return suggestions(result.groups, rules, FakeModel())


def test_only_ambiguous_and_unmapped_groups_get_a_suggestion(rules: Rules) -> None:
    got = mixed(rules)
    assert sorted(got) == sorted(
        [
            ("utm_source", "value", "podcast"),
            ("utm_campaign", "value", "202611_an_atlas_leadgen"),
            ("utm_campaign", "value", "202613_na_atlas_leadgen"),
            ("key:utm_zzzzzz", "key", "utm_zzzzzz"),
            ("utm_content", "value", "café"),
        ]
    )
    assert ELIGIBLE_METHODS == ("AMBIGUOUS", "UNMAPPED")


def test_every_suggestion_is_labelled(rules: Rules) -> None:
    for text in mixed(rules).values():
        assert text.startswith(f"{FAKE_LABEL}: ")
    assert FAKE_LABEL == "fake model suggestion, not a real model"


def test_fake_template_text(rules: Rules) -> None:
    got = mixed(rules)
    assert got[("utm_source", "value", "podcast")] == (
        f"{FAKE_LABEL}: 'podcast' is not in your taxonomy. If it is a real source, add it to"
        " sources.vocab and pairs; if it is a misspelling, add it to sources.aliases."
    )
    assert got[("utm_campaign", "value", "202611_an_atlas_leadgen")] == (
        f"{FAKE_LABEL}: a campaign token is equally close to more than one vocabulary entry (REGION);"
        " rename the campaign by hand."
    )
    assert got[("utm_campaign", "value", "202613_na_atlas_leadgen")] == (
        f"{FAKE_LABEL}: the campaign does not fit date_region_product_objective (DATE); rename it by hand."
    )
    assert got[("key:utm_zzzzzz", "key", "utm_zzzzzz")] == (
        f"{FAKE_LABEL}: 'utm_zzzzzz' is not a known utm parameter; rename it to a known parameter"
        " or remove it."
    )
    assert got[("utm_content", "value", "café")] == (
        f"{FAKE_LABEL}: 'café' has characters outside a-z, 0-9 and '-'; rewrite it by hand."
    )


def test_ambiguous_source_and_medium(rules: Rules) -> None:
    # The v1 source and medium vocabularies have no tie reachable from a short value, so the group is built
    # directly: the template depends only on slot, field, raw and method.
    model = FakeModel()
    g = Group("utm_medium", "value", "xx", Proposal(None, "AMBIGUOUS", 0), ["T08"], 1, 1)
    assert model.suggest(g, rules) == (
        f"{FAKE_LABEL}: 'xx' is equally close to more than one medium; add it to mediums.aliases"
        " to say which one it means."
    )


def test_suggestions_are_deterministic(rules: Rules) -> None:
    assert mixed(rules) == mixed(rules)


def test_report_column_added_and_proposals_unchanged(rules: Rules) -> None:
    result = audit(
        rows(
            f"{U}utm_source=podcast&utm_medium=cpc&utm_campaign={CAMP}",
            f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}",
        ),
        rules,
    )
    plain = render_report(result, INPUTS).decode()
    fake = render_report(result, INPUTS, suggestions(result.groups, rules, FakeModel())).decode()
    assert "fake model suggestion, not a real model</th>" in fake
    assert "fake model suggestion" not in plain
    assert "on: fake model, not a real model" in fake

    def fix_rows(page: str) -> list[str]:
        table = page.split('<h2 id="s4">', 1)[1].split("</table>", 1)[0]
        return re.findall(r"<tr><td.*?</tr>", table)

    with_column = fix_rows(fake)
    assert [re.sub(r"<td>[^<]*</td></tr>$", "</tr>", r) for r in with_column] == fix_rows(plain)
    assert "not in your taxonomy" in with_column[0]
    assert with_column[1].endswith("<td></td></tr>")  # Google: NORMALISE, no suggestion


def test_models_registry_has_only_the_fake() -> None:
    assert list(MODELS) == ["fake"]
    model: SuggestionModel = MODELS["fake"]()
    assert model.name == "fake"


def test_suggest_module_has_no_network_environment_or_sdk() -> None:
    src = (ROOT / "src" / "tagrule" / "suggest.py").read_text(encoding="utf-8")
    for banned in (
        "import os",
        "import socket",
        "urllib",
        "http",
        "subprocess",
        "os.environ",
        "getenv",
        "anthropic",
        "openai",
        "API_KEY",
    ):
        assert banned not in src


def test_whitespace_in_a_quoted_raw_value_is_drawn(rules: Rules) -> None:
    # D-057 inside the fake text: ' podcast' must not look like 'podcast'. Prose spaces stay spaces.
    g = Group("utm_source", "value", " podcast", Proposal(None, "UNMAPPED", 0), ["T05", "T08"], 1, 1)
    assert FakeModel().suggest(g, rules).startswith(f"{FAKE_LABEL}: '␠podcast' is not in your taxonomy.")


def test_campaign_reasons_use_the_raw_value_not_the_marked_one(rules: Rules) -> None:
    g = Group(
        "utm_campaign", "value", " 202613_na_atlas_leadgen", Proposal(None, "UNMAPPED", 0), ["T11"], 1, 1
    )
    assert "(DATE)" in FakeModel().suggest(g, rules)
