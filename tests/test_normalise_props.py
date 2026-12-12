"""TR-02 property: the normaliser is idempotent (PRD 4.2)."""

from hypothesis import given
from hypothesis import strategies as st

from tagrule.normalise import Kind, normalise, passes_charset

values = st.text(alphabet="aZ9 \t\r\n_-./é+%", max_size=20)


@given(values)
def test_idempotent_token(v: str) -> None:
    once = normalise(v, "token")
    assert normalise(once, "token") == once


@given(values)
def test_idempotent_campaign(v: str) -> None:
    once = normalise(v, "campaign")
    assert normalise(once, "campaign") == once


@given(values)
def test_never_deletes_letters_or_digits(v: str) -> None:
    keep = [c.lower() for c in v if c.isalnum() and c.isascii()]
    assert [c for c in normalise(v, "token") if c.isalnum() and c.isascii()] == keep


def test_charsets() -> None:
    assert passes_charset("paid-social", "token")
    assert not passes_charset("paid_social", "token")
    assert passes_charset("202611_na_atlas_leadgen", "campaign")
    assert not passes_charset("café", "token")
    assert not passes_charset("", "token")


# Five-lens review 2026-12-12: the same properties over arbitrary text, not only a 15-character alphabet.
@given(st.text(max_size=40))
def test_idempotent_any_text(v: str) -> None:
    kinds: tuple[Kind, ...] = ("token", "campaign")
    for kind in kinds:
        once = normalise(v, kind)
        assert normalise(once, kind) == once


@given(st.text(max_size=40))
def test_never_deletes_letters_or_digits_any_text(v: str) -> None:
    keep = [c.lower() for c in v if c.isalnum() and c.isascii()]
    assert [c for c in normalise(v, "campaign") if c.isalnum() and c.isascii()] == keep
