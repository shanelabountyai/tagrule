"""TR-01: the loader refuses each broken rule in PRD 3.1 and names the key."""

import copy
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from conftest import RULES_PATH
from tagrule.rules import RulesError, load_rules, parse_rules, rules_hash

BASE: dict[str, Any] = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))


def test_v1_loads_and_hash_is_stable() -> None:
    a, b = load_rules(RULES_PATH), parse_rules(copy.deepcopy(BASE))
    assert rules_hash(a) == rules_hash(b)
    assert len(rules_hash(a)) == 64


def test_hash_changes_with_content() -> None:
    data = copy.deepcopy(BASE)
    data["sources"]["vocab"].append("quora")
    assert rules_hash(parse_rules(data)) != rules_hash(load_rules(RULES_PATH))


def _set(path: list[str], value: Any) -> Callable[[dict[str, Any]], None]:
    def apply(d: dict[str, Any]) -> None:
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = value

    return apply


CASES = [
    ("version", _set(["version"], 2)),
    ("sources.aliases", _set(["sources", "aliases", "x"], "notreal")),
    ("sources.aliases", _set(["sources", "aliases", "google"], "google")),
    ("mediums.vocab", _set(["mediums", "vocab"], ["cpc", "cpc"])),
    ("sources.vocab", _set(["sources", "vocab"], ["Google"])),
    ("pairs", _set(["pairs", "tiktok"], ["cpc"])),
    ("pairs.google", _set(["pairs", "google"], ["fax"])),
    ("separators.token", _set(["separators", "token"], "_")),
    ("campaign.tokens", _set(["campaign", "tokens"], ["date", "region"])),
    ("campaign.region", _set(["campaign", "region"], ["na", "na"])),
    ("campaign.product", _set(["campaign", "product"], ["at-las"])),
    ("campaign.date", _set(["campaign", "date", "min_year"], 2030)),
    ("params", _set(["params", "optional"], ["utm_source"])),
    ("extra", _set(["extra"], 1)),
]


@pytest.mark.parametrize(("key", "mutate"), CASES, ids=[f"{i}-{k}" for i, (k, _) in enumerate(CASES)])
def test_loader_refusals_name_the_key(key: str, mutate: Callable[[dict[str, Any]], None]) -> None:
    data = copy.deepcopy(BASE)
    mutate(data)
    with pytest.raises(RulesError) as info:
        parse_rules(data)
    assert str(info.value).startswith(key)


def test_top_level_must_be_mapping() -> None:
    with pytest.raises(RulesError):
        parse_rules(["not", "a", "mapping"])


# Five-lens review 2026-12-12: further refusals (D-030, D-031, D-032, D-025).
MORE_CASES = [
    ("params.required", _set(["params", "required"], ["utm_campaign", "utm_medium", "utm_source"])),
    ("sources.aliases", _set(["sources", "aliases", "Google Ads"], "google")),
    ("mediums.aliases", _set(["mediums", "aliases", "PPC"], "cpc")),
    ("separators.campaign", _set(["separators", "campaign"], "-")),
    ("separators.token", _set(["separators", "token"], "--")),
    ("version", _set(["version"], "1")),
]


@pytest.mark.parametrize(
    ("key", "mutate"), MORE_CASES, ids=[f"{i}-{k}" for i, (k, _) in enumerate(MORE_CASES)]
)
def test_more_loader_refusals_name_the_key(key: str, mutate: Callable[[dict[str, Any]], None]) -> None:
    data = copy.deepcopy(BASE)
    mutate(data)
    with pytest.raises(RulesError) as info:
        parse_rules(data)
    assert str(info.value).startswith(key)


def test_missing_required_key_is_refused() -> None:
    data = copy.deepcopy(BASE)
    del data["sources"]
    with pytest.raises(RulesError, match=r"^sources: "):
        parse_rules(data)


V1_TEXT = RULES_PATH.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        # PRD 3.1: a duplicate entry is refused; YAML mapping keys included (D-032).
        (
            V1_TEXT.replace("    fb: facebook\n", "    fb: facebook\n    fb: instagram\n"),
            "duplicate key 'fb'",
        ),
        (V1_TEXT.replace("  bing: [cpc]\n", "  bing: [cpc]\n  bing: [display]\n"), "duplicate key 'bing'"),
        ("params: [\n", "invalid YAML at line 2"),
        ("version: !!python/object:os.system 1\n", "invalid YAML"),
    ],
    ids=["dup-alias", "dup-pair", "unclosed-list", "python-tag"],
)
def test_load_rules_refuses_bad_files(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "t.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(RulesError) as info:
        load_rules(path)
    assert str(info.value).startswith(str(path))
    assert message in str(info.value)


def test_load_rules_refuses_non_utf8(tmp_path: Path) -> None:
    path = tmp_path / "t.yaml"
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(RulesError, match="not valid UTF-8"):
        load_rules(path)
