"""Load and validate rules/taxonomy.yaml (PRD 3.1) and compute the rules hash."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError, model_validator

TOKEN_CHARSET = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CAMPAIGN_CHARSET = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
CAMPAIGN_TOKENS = ["date", "region", "product", "objective"]
# v1 checks are written for these three required params, in PRD 4.4 slot order (D-030).
REQUIRED_PARAMS = ["utm_source", "utm_medium", "utm_campaign"]
# PRD 4.4 slot order for the named slots; further optional params follow in taxonomy order (D-029).
SLOT_ORDER = [*REQUIRED_PARAMS, "utm_content", "utm_term"]

DEFAULT_RULES_PATH = Path("rules/taxonomy.yaml")


class RulesError(ValueError):
    """The taxonomy file breaks a rule in PRD 3.1. The message names the key."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Params(_Strict):
    required: list[str]
    optional: list[str]


class Separators(_Strict):
    token: str
    campaign: str


class Vocab(_Strict):
    vocab: list[str]
    aliases: dict[str, str] = Field(default_factory=dict)


class DateRule(_Strict):
    min_year: int
    max_year: int


class Campaign(_Strict):
    tokens: list[str]
    date: DateRule
    region: list[str]
    product: list[str]
    objective: list[str]


class Rules(_Strict):
    version: StrictInt
    params: Params
    separators: Separators
    sources: Vocab
    mediums: Vocab
    pairs: dict[str, list[str]]
    campaign: Campaign

    @model_validator(mode="after")
    def _check(self) -> Rules:
        _validate(self)
        return self

    @property
    def known_params(self) -> list[str]:
        """Known param names in slot order: PRD 4.4's named slots, then other optional params (D-029)."""
        names = [*self.params.required, *self.params.optional]
        return [n for n in SLOT_ORDER if n in names] + [n for n in names if n not in SLOT_ORDER]

    def campaign_vocab(self, token: str) -> list[str]:
        vocab: list[str] = getattr(self.campaign, token)
        return vocab


def _no_duplicates(key: str, values: list[str]) -> None:
    seen: set[str] = set()
    for v in values:
        if v in seen:
            raise RulesError(f"{key}: duplicate entry {v!r}")
        seen.add(v)


def _charset(key: str, values: list[str], pattern: re.Pattern[str]) -> None:
    for v in values:
        if not pattern.fullmatch(v):
            raise RulesError(f"{key}: entry {v!r} fails its own charset")


def _validate(r: Rules) -> None:
    if r.version != 1:
        raise RulesError(f"version: expected 1, got {r.version}")
    if r.params.required != REQUIRED_PARAMS:
        raise RulesError(f"params.required: v1 requires exactly {REQUIRED_PARAMS}")
    _no_duplicates("params", [*r.params.required, *r.params.optional])
    for name in r.known_params:
        if name != name.strip().lower() or not name.startswith("utm"):
            raise RulesError(f"params: {name!r} must be lowercase and start with 'utm'")
    # v1 fixes the separators (D-009); the normaliser and charsets are written for these two.
    if r.separators.token != "-":
        raise RulesError("separators.token: v1 requires '-'")
    if r.separators.campaign != "_":
        raise RulesError("separators.campaign: v1 requires '_'")
    for key, voc in (("sources", r.sources), ("mediums", r.mediums)):
        _no_duplicates(f"{key}.vocab", voc.vocab)
        _charset(f"{key}.vocab", voc.vocab, TOKEN_CHARSET)
        for alias, target in voc.aliases.items():
            if target not in voc.vocab:
                raise RulesError(f"{key}.aliases: target {target!r} of {alias!r} is not in the vocab")
            if alias in voc.vocab:
                raise RulesError(f"{key}.aliases: alias {alias!r} equals a vocab entry")
            # M2 compares the normalised value, so an alias key that is not already normalised
            # could never match (D-031).
            if not TOKEN_CHARSET.fullmatch(alias):
                raise RulesError(f"{key}.aliases: alias {alias!r} fails the token charset")
    for source, mediums in r.pairs.items():
        if source not in r.sources.vocab:
            raise RulesError(f"pairs: unknown source {source!r}")
        _no_duplicates(f"pairs.{source}", mediums)
        for m in mediums:
            if m not in r.mediums.vocab:
                raise RulesError(f"pairs.{source}: unknown medium {m!r}")
    if r.campaign.tokens != CAMPAIGN_TOKENS:
        raise RulesError(f"campaign.tokens: must be {CAMPAIGN_TOKENS}")
    if r.campaign.date.min_year > r.campaign.date.max_year:
        raise RulesError("campaign.date: min_year is after max_year")
    for token in ("region", "product", "objective"):
        values = r.campaign_vocab(token)
        _no_duplicates(f"campaign.{token}", values)
        _charset(f"campaign.{token}", values, TOKEN_CHARSET)
        for v in values:
            if "-" in v:
                raise RulesError(f"campaign.{token}: entry {v!r} may not contain a separator")


def parse_rules(data: Any) -> Rules:
    """Validate already-parsed YAML data. Raises RulesError."""
    if not isinstance(data, dict):
        raise RulesError("taxonomy: top level must be a mapping")
    try:
        return Rules.model_validate(data)
    except RulesError:
        raise
    except ValidationError as exc:
        first = exc.errors()[0]
        ctx_err = first.get("ctx", {}).get("error")
        if isinstance(ctx_err, RulesError):
            raise ctx_err from None
        loc = ".".join(str(p) for p in first["loc"])
        raise RulesError(f"{loc}: {first['msg']}") from None


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that refuses a duplicate mapping key instead of keeping the last one (PRD 3.1)."""


class DuplicateKeyError(yaml.YAMLError):
    def __init__(self, key: object, line: int) -> None:
        super().__init__(f"duplicate key {key!r} at line {line}")


def _construct_unique_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False) -> Any:
    seen: set[object] = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise DuplicateKeyError(key, key_node.start_mark.line + 1)
        seen.add(key)
    return loader.construct_mapping(node, deep=deep)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping)


def load_rules(path: Path = DEFAULT_RULES_PATH) -> Rules:
    """Read, parse and validate a taxonomy file. Every failure is a RulesError (exit 2 in the CLI)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RulesError(f"{path}: cannot read ({exc.strerror})") from None
    except UnicodeDecodeError:
        raise RulesError(f"{path}: not valid UTF-8") from None
    try:
        data = yaml.load(text, Loader=_UniqueKeyLoader)  # _UniqueKeyLoader is a SafeLoader subclass
    except DuplicateKeyError as exc:
        raise RulesError(f"{path}: {exc}") from None
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" at line {mark.line + 1}, column {mark.column + 1}" if mark is not None else ""
        problem = getattr(exc, "problem", None) or "cannot parse"
        raise RulesError(f"{path}: invalid YAML{where} ({problem})") from None
    return parse_rules(data)


def rules_hash(rules: Rules) -> str:
    """SHA-256 of the canonical JSON of the parsed rules (keys sorted, no whitespace, UTF-8)."""
    canonical = json.dumps(rules.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
