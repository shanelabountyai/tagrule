"""TR-01: the loader refuses each broken rule in PRD 3.1 and names the key."""

import copy
from collections.abc import Callable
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
