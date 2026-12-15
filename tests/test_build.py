"""Link builder, PRD 3.2, 3.3 and 7 (TR-09: E-58-E-63). Golden cases read fixtures/golden/phase2.yaml."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from conftest import PHASE2_GOLDEN_PATH, RULES_PATH
from tagrule.build import BRIEF_HEADER, Brief, assemble_url, build_link, load_briefs, write_links
from tagrule.cli import app
from tagrule.csvio import InputError
from tagrule.rules import Rules

PHASE2: dict[str, list[dict[str, Any]]] = yaml.safe_load(PHASE2_GOLDEN_PATH.read_text(encoding="utf-8"))
runner = CliRunner()
R = ["--rules", str(RULES_PATH)]
HEADER = ",".join(BRIEF_HEADER)


def brief(brief_id: str = "b1", **fields: str) -> Brief:
    base: dict[str, str] = {
        "base_url": "https://shop.example.com/atlas",
        "source": "google",
        "medium": "cpc",
        "date": "202611",
        "region": "na",
        "product": "atlas",
        "objective": "leadgen",
        "content": "",
        "term": "",
    }
    base.update(fields)
    return Brief(brief_id=brief_id, **base)


def test_phase2_build_ids() -> None:
    assert [c["id"] for c in PHASE2["build"]] == ["E-58", "E-59", "E-60", "E-61", "E-62", "E-63"]


@pytest.mark.parametrize("case", PHASE2["build"], ids=[c["id"] for c in PHASE2["build"]])
def test_golden_build(case: dict[str, Any], rules: Rules) -> None:
    b = Brief(brief_id=case["id"], **case["brief"])
    for run in case["runs"]:
        got = build_link(b, rules, fix=run["fix"])
        assert (got.status, got.url, got.codes) == (run["status"], run["url"], run["codes"])


# PRD 7: "A base_url that already has a key with identity starting utm -> REFUSED with code B01".
def test_base_with_utm_is_refused_b01(rules: Rules) -> None:
    got = build_link(brief(base_url="https://shop.example.com/p?UTM_Source=x"), rules)
    assert (got.status, got.url, got.codes) == ("REFUSED", "", ["B01"])


def test_b01_is_never_fixed_and_lists_other_codes(rules: Rules) -> None:
    # Source Google is T04 and fixable (NORMALISE 100), but B01 still refuses; codes sorted (D-042).
    b = brief(base_url="https://shop.example.com/p?a=1&utm_id=7", source="Google")
    got = build_link(b, rules)
    assert got.codes == ["B01", "T04"]
    fixed = build_link(b, rules, fix=True)
    assert (fixed.status, fixed.codes) == ("REFUSED", ["B01"])


def test_utm_in_fragment_is_not_b01(rules: Rules) -> None:
    # Q1: the fragment is cut before the query is read, so '#x?utm_source=a' has no params.
    got = build_link(brief(base_url="https://shop.example.com/p#x?utm_source=a"), rules)
    assert got.status == "OK"
    assert got.url == (
        "https://shop.example.com/p?utm_source=google&utm_medium=cpc"
        "&utm_campaign=202611_na_atlas_leadgen#x?utm_source=a"
    )


def test_fix_applies_alias_95(rules: Rules) -> None:
    # fb -> facebook ALIAS 95 >= 95; ppc would not pair with facebook, so use paid-social.
    got = build_link(brief(source="fb", medium="paid-social"), rules, fix=True)
    assert got.status == "OK"
    assert "utm_source=facebook&utm_medium=paid-social" in got.url
    assert build_link(brief(source="fb", medium="paid-social"), rules).codes == ["T09"]


def test_fix_then_pair_refuses(rules: Rules) -> None:
    # fb -> facebook by --fix, then facebook/cpc is not an allowed pair: T10 after fixes (PRD 7).
    got = build_link(brief(source="fb", medium="cpc"), rules, fix=True)
    assert (got.status, got.codes) == ("REFUSED", ["T10"])


def test_campaign_tokens_normalised_by_fix(rules: Rules) -> None:
    # Campaign = 202611_NA_Atlas_leadgen: T04, NORMALISE 100 -> fixed to lower case.
    b = brief(region="NA", product="Atlas")
    assert build_link(b, rules).codes == ["T04"]
    got = build_link(b, rules, fix=True)
    assert got.status == "OK"
    assert got.url.endswith("utm_campaign=202611_na_atlas_leadgen")


def test_campaign_edit_is_never_applied(rules: Rules) -> None:
    # atlass -> atlas is EDIT 80 (E-29), below 95: refused with T11 even with --fix.
    got = build_link(brief(product="atlass"), rules, fix=True)
    assert (got.status, got.codes) == ("REFUSED", ["T11"])


def test_missing_required_refuses_t01(rules: Rules) -> None:
    got = build_link(brief(medium=""), rules, fix=True)
    assert (got.status, got.codes) == ("REFUSED", ["T01"])
    empty_campaign = build_link(brief(date="", region="", product="", objective=""), rules)
    assert empty_campaign.codes == ["T01"]


def test_content_and_term_order_and_fix(rules: Rules) -> None:
    # Content 'Hero Banner' is T04+T05 -> hero-banner NORMALISE 100 (E-46); term last.
    b = brief(content="Hero Banner", term="trail-boots")
    assert build_link(b, rules).codes == ["T04", "T05"]
    got = build_link(b, rules, fix=True)
    assert got.url.endswith("&utm_content=hero-banner&utm_term=trail-boots")


def test_whitespace_only_optional_is_omitted(rules: Rules) -> None:
    # D-034: an optional value that normalises to empty is treated as empty, so it is not in the URL.
    got = build_link(brief(content="  "), rules)
    assert got.status == "OK"
    assert "utm_content" not in got.url


def test_content_charset_failure_refuses(rules: Rules) -> None:
    # 'café' fails the token charset: T07, UNMAPPED 0, not fixable.
    got = build_link(brief(content="café"), rules, fix=True)
    assert (got.status, got.codes) == ("REFUSED", ["T07"])


@pytest.mark.parametrize(
    ("base", "expected"),
    [
        ("https://shop.example.com/p", "https://shop.example.com/p?a=1&b=2"),
        ("https://shop.example.com/p?", "https://shop.example.com/p?a=1&b=2"),
        ("https://shop.example.com/p?x=1&", "https://shop.example.com/p?x=1&a=1&b=2"),
        ("https://shop.example.com/p?x=1", "https://shop.example.com/p?x=1&a=1&b=2"),
        ("https://shop.example.com/p?x=1#f", "https://shop.example.com/p?x=1&a=1&b=2#f"),
        ("https://shop.example.com/p#f?g", "https://shop.example.com/p?a=1&b=2#f?g"),
    ],
)
def test_assemble_url(base: str, expected: str) -> None:
    assert assemble_url(base, [("a", "1"), ("b", "2")]) == expected


def _write(tmp_path: Path, text: str, name: str = "briefs.csv") -> Path:
    p = tmp_path / name
    p.write_bytes(text.encode("utf-8"))
    return p


def test_load_briefs_reads_quoted_rows(tmp_path: Path) -> None:
    p = _write(
        tmp_path, f'{HEADER}\nb1,"https://shop.example.com/p?a=1,2",google,cpc,202611,na,atlas,leadgen,,\n'
    )
    (b,) = load_briefs(p)
    assert b.base_url == "https://shop.example.com/p?a=1,2"
    assert (b.content, b.term) == ("", "")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("brief_id,base_url\nb1,x\n", "header"),
        (f"{HEADER}\nb1,https://x.example.com,google,cpc,202611,na,atlas,leadgen,\n", "line 2"),
        (f"{HEADER}\n,https://x.example.com,google,cpc,202611,na,atlas,leadgen,,\n", "brief_id"),
        (f"{HEADER}\nb1,,google,cpc,202611,na,atlas,leadgen,,\n", "base_url"),
        (
            f"{HEADER}\nb1,https://x.example.com,google,cpc,202611,na,atlas,leadgen,,\n"
            "b1,https://x.example.com,google,cpc,202611,na,atlas,leadgen,,\n",
            "duplicate brief_id 'b1'",
        ),
        ("", "header"),
    ],
)
def test_load_briefs_contract_errors(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(InputError, match=message):
        load_briefs(_write(tmp_path, text))


def test_load_briefs_not_utf8(tmp_path: Path) -> None:
    p = tmp_path / "b.csv"
    p.write_bytes(HEADER.encode() + b"\nb1,https://x.example.com,caf\xe9,cpc,202611,na,atlas,leadgen,,\n")
    with pytest.raises(InputError, match="UTF-8"):
        load_briefs(p)


def test_write_links_bytes(tmp_path: Path, rules: Rules) -> None:
    out = tmp_path / "links.csv"
    write_links(out, [build_link(brief("b1"), rules), build_link(brief("b2", source="Google"), rules)])
    assert out.read_bytes() == (
        b"brief_id,status,url,codes\n"
        b"b1,OK,https://shop.example.com/atlas?utm_source=google&utm_medium=cpc"
        b"&utm_campaign=202611_na_atlas_leadgen,\n"
        b"b2,REFUSED,,T04\n"
    )


def test_cli_build_exit_codes(tmp_path: Path) -> None:
    good = _write(tmp_path, f"{HEADER}\nb1,https://shop.example.com/p,google,cpc,202611,na,atlas,leadgen,,\n")
    out = tmp_path / "links.csv"
    result = runner.invoke(app, ["build", str(good), "--out", str(out), *R])
    assert result.exit_code == 0
    assert "1 briefs: 1 OK, 0 REFUSED" in result.stdout

    bad = _write(
        tmp_path,
        f"{HEADER}\nb1,https://shop.example.com/p,Google,ppc,202611,na,atlas,leadgen,,\n",
        "bad.csv",
    )
    result = runner.invoke(app, ["build", str(bad), "--out", str(out), *R])
    assert result.exit_code == 1
    assert "REFUSED b1: T04;T09" in result.stdout
    assert out.read_text(encoding="utf-8").splitlines()[1] == "b1,REFUSED,,T04;T09"

    result = runner.invoke(app, ["build", str(bad), "--out", str(out), "--fix", *R])
    assert result.exit_code == 0
    assert "utm_source=google&utm_medium=cpc" in out.read_text(encoding="utf-8")


def test_cli_build_bad_input_exits_2(tmp_path: Path) -> None:
    bad = _write(tmp_path, "nope\n")
    result = runner.invoke(app, ["build", str(bad), "--out", str(tmp_path / "o.csv"), *R])
    assert result.exit_code == 2
    assert "error:" in result.stderr
    assert not (tmp_path / "o.csv").exists()


# Independent review 2026-12-15 (D-049): --fix must not hide an empty or misplaced campaign field.
@pytest.mark.parametrize(
    "fields",
    [
        {"date": "202611_na", "region": ""},
        {"region": "na_atlas", "product": ""},
        {"region": ""},
        {"product": "Atlas Beacon"},
    ],
)
def test_fix_never_rewrites_a_campaign_with_bad_fields(rules: Rules, fields: dict[str, str]) -> None:
    got = build_link(brief(**fields), rules, fix=True)
    assert got.status == "REFUSED"
    assert got.url == ""


def test_cli_build_unwritable_out_exits_2(tmp_path: Path) -> None:
    good = _write(tmp_path, f"{HEADER}\nb1,https://shop.example.com/p,google,cpc,202611,na,atlas,leadgen,,\n")
    for out in (tmp_path / "no" / "dir" / "links.csv", tmp_path):
        result = runner.invoke(app, ["build", str(good), "--out", str(out), *R])
        assert result.exit_code == 2
        assert result.stderr.startswith("error:")
        assert "Traceback" not in result.stdout + result.stderr


def test_bom_is_accepted(tmp_path: Path) -> None:
    # D-050: spreadsheet tools often save UTF-8 CSV with a byte-order mark.
    p = tmp_path / "b.csv"
    p.write_bytes(
        b"\xef\xbb\xbf"
        + f"{HEADER}\nb1,https://x.example.com,google,cpc,202611,na,atlas,leadgen,,\n".encode()
    )
    assert [b.brief_id for b in load_briefs(p)] == ["b1"]
