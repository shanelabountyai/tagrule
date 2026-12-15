from hypothesis import given
from hypothesis import strategies as st

from tagrule.distance import osa

words = st.text(alphabet="abcde-_", max_size=8)


def test_known_distances() -> None:
    assert osa("", "") == 0
    assert osa("", "abc") == 3
    assert osa("google", "google") == 0
    assert osa("gogle", "google") == 1
    assert osa("faecbook", "facebook") == 1  # adjacent transposition costs 1
    assert osa("ca", "abc") == 3  # OSA, not full Damerau-Levenshtein (which gives 2)
    assert osa("googleads", "google") == 3


@given(words, words)
def test_symmetric(a: str, b: str) -> None:
    assert osa(a, b) == osa(b, a)


@given(words)
def test_zero_only_for_equal(a: str) -> None:
    assert osa(a, a) == 0
    assert osa(a, a + "x") == 1
