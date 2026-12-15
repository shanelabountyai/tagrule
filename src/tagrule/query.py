"""Query parsing, PRD 4.1 (Q1-Q5)."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import unquote

_TRIM = " \t\r\n"


@dataclass(frozen=True)
class QueryParam:
    raw_key: str  # decoded key, as written
    identity: str  # Q4: trimmed, ASCII-lowercased
    value: str  # decoded value


def decode(text: str) -> str:
    """Q3: '+' becomes a space, then percent-decode as UTF-8 (invalid bytes become U+FFFD)."""
    return unquote(text.replace("+", " "), encoding="utf-8", errors="replace")


def ascii_lower(text: str) -> str:
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in text)


def identity_of(raw_key: str) -> str:
    return ascii_lower(raw_key.strip(_TRIM))


def parse_query(url: str) -> list[QueryParam]:
    """Q1-Q4: ordered params of the URL's query; empty when there is no query."""
    before_fragment = url.split("#", 1)[0]
    if "?" not in before_fragment:
        return []
    query = before_fragment.split("?", 1)[1]
    params: list[QueryParam] = []
    for piece in query.split("&"):
        if piece == "":
            continue
        key, _, value = piece.partition("=")
        raw_key = decode(key)
        params.append(QueryParam(raw_key=raw_key, identity=identity_of(raw_key), value=decode(value)))
    return params


def is_tagged(params: list[QueryParam]) -> bool:
    """Q5."""
    return any(p.identity.startswith("utm") for p in params)
