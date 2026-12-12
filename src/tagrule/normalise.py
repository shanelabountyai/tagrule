"""Value normaliser, PRD 4.2 (N1-N4), and the charsets of PRD 3.6."""

from __future__ import annotations

import re
from typing import Literal

from tagrule.query import ascii_lower
from tagrule.rules import CAMPAIGN_CHARSET, TOKEN_CHARSET

Kind = Literal["token", "campaign"]

WHITESPACE = " \t\r\n"
SEPARATOR_CLASS = WHITESPACE + "_-./"
_SEPARATOR_RUN = re.compile(r"[ \t\r\n_\-./]+")
CANONICAL_SEPARATOR: dict[Kind, str] = {"token": "-", "campaign": "_"}


def normalise(value: str, kind: Kind) -> str:
    sep = CANONICAL_SEPARATOR[kind]
    v = value.strip(WHITESPACE)  # N1
    v = ascii_lower(v)  # N2
    v = _SEPARATOR_RUN.sub(sep, v)  # N3
    return v.strip(sep)  # N4


def passes_charset(value: str, kind: Kind) -> bool:
    pattern = TOKEN_CHARSET if kind == "token" else CAMPAIGN_CHARSET
    return pattern.fullmatch(value) is not None
