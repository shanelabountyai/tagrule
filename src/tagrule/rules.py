"""Load and validate rules/taxonomy.yaml (PRD 3.1) and compute the rules hash."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

TOKEN_CHARSET = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CAMPAIGN_CHARSET = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
CAMPAIGN_TOKENS = ["date", "region", "product", "objective"]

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
    version: int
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
        return [*self.params.required, *self.params.optional]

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
    _no_duplicates("params", r.known_params)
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


def load_rules(path: Path = DEFAULT_RULES_PATH) -> Rules:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RulesError(f"{path}: cannot read ({exc.strerror})") from None
    return parse_rules(yaml.safe_load(text))


def rules_hash(rules: Rules) -> str:
    """SHA-256 of the canonical JSON of the parsed rules (keys sorted, no whitespace, UTF-8)."""
    canonical = json.dumps(rules.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
