from tagrule.query import is_tagged, parse_query


def test_fragment_question_mark_is_not_a_query() -> None:
    assert parse_query("https://shop.example.com/p#frag?utm_source=google") == []


def test_query_stops_at_fragment_and_drops_empty_pieces() -> None:
    params = parse_query("https://shop.example.com/p?&utm_source=google&&flag#x=1")
    assert [(p.raw_key, p.value) for p in params] == [("utm_source", "google"), ("flag", "")]


def test_plus_and_percent_decoding() -> None:
    (p,) = parse_query("https://shop.example.com/p?utm_content=Hero+Banner%2Fv2")
    assert p.value == "Hero Banner/v2"


def test_invalid_utf8_becomes_replacement_char() -> None:
    (p,) = parse_query("https://shop.example.com/p?utm_source=%FF")
    assert p.value == "�"


def test_identity_and_tagged() -> None:
    params = parse_query("https://shop.example.com/p?%20UTM_Source%20=google")
    assert params[0].identity == "utm_source"
    assert is_tagged(params)
    assert not is_tagged(parse_query("https://shop.example.com/p?gclid=abc"))
