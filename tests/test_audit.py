"""Audit, PRD 3.4, 3.5, 6 and 9.5 (TR-09 E-57). Expected values are derived by hand in the comments."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from conftest import FIXTURES, PHASE2_GOLDEN_PATH, RULES_PATH
from tagrule.audit import EXPORT_HEADER, ExportRow, audit, fixes_csv, load_export, variant_clusters
from tagrule.cli import app
from tagrule.csvio import InputError
from tagrule.rules import Rules

PHASE2: dict[str, list[dict[str, Any]]] = yaml.safe_load(PHASE2_GOLDEN_PATH.read_text(encoding="utf-8"))
runner = CliRunner()
R = ["--rules", str(RULES_PATH)]
U = "https://shop.example.com/p?"
CAMP = "202611_na_atlas_leadgen"
OK = f"utm_source=google&utm_medium=cpc&utm_campaign={CAMP}"
HEADER = "slot,field,raw,proposed,method,confidence,codes,rows,sessions\n"


def rows(*items: tuple[str, int]) -> list[ExportRow]:
    return [ExportRow(f"a{i + 1}", "2026-11-01", url, s) for i, (url, s) in enumerate(items)]


@pytest.mark.parametrize("case", PHASE2["clusters"], ids=[c["id"] for c in PHASE2["clusters"]])
def test_golden_clusters(case: dict[str, Any], rules: Rules) -> None:
    got = variant_clusters({case["slot"]: set(case["raws"])}, rules)
    assert [
        {"slot": c.slot, "value": c.value, "members": c.members, "non_canonical": c.non_canonical}
        for c in got
    ] == case["clusters"]


def test_e57_through_an_export(rules: Rules) -> None:
    # The same four spellings arriving as URLs; the leading space is %20 on the wire (Q3).
    raws = ["202611_na_atlas_leadgen", "202611_NA_atlas_leadgen", "202611-na-atlas-leadgen", "%20" + CAMP]
    result = audit(rows(*[(f"{U}utm_source=google&utm_medium=cpc&utm_campaign={r}", 1) for r in raws]), rules)
    (cluster,) = result.clusters
    assert (cluster.slot, cluster.value, len(cluster.members), cluster.non_canonical) == (
        "utm_campaign",
        CAMP,
        4,
        3,
    )


def test_clusters_skip_invalid_and_singletons(rules: Rules) -> None:
    # fb normalises to fb: not a vocab entry, so it is not a valid value (9.5) and joins no cluster.
    # Google and google -> google (2 members). cpc alone -> no cluster. Content Hero+Banner / hero-banner.
    got = variant_clusters(
        {
            "utm_source": {"Google", "google", "fb"},
            "utm_medium": {"cpc"},
            "utm_content": {"Hero Banner", "hero-banner", "café"},
        },
        rules,
    )
    assert [(c.slot, c.value, c.members, c.non_canonical) for c in got] == [
        ("utm_source", "google", ["Google", "google"], 1),
        ("utm_content", "hero-banner", ["Hero Banner", "hero-banner"], 1),
    ]


def test_hand_derived_six_row_export(rules: Rules) -> None:
    # a1, a2: source Google -> T04, google NORMALISE 100; sessions 100 + 50 = 150, 2 rows.
    # a3: fb -> T09 facebook ALIAS 95 (facebook/paid-social allowed); 200.
    # a4: untagged (300). a5: clean (400). a6: newsletter/cpc -> pair T10, NONE 0; 150.
    # Tagged n = 100 + 50 + 200 + 400 + 150 = 900; affected k = 900 - 400 = 500.
    # share = floor(500 * 10000 / 900) = floor(5555.5) = 5555 bps -> 55.55%.
    # Sort: 200 first; the two 150s by slot order (utm_source before pair).
    result = audit(
        rows(
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 100),
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 50),
            (f"{U}utm_source=fb&utm_medium=paid-social&utm_campaign={CAMP}", 200),
            (f"{U}ref=home", 300),
            (f"{U}{OK}", 400),
            (f"{U}utm_source=newsletter&utm_medium=cpc&utm_campaign={CAMP}", 150),
        ),
        rules,
    )
    assert (result.affected_sessions, result.tagged_sessions, result.untagged_sessions) == (500, 900, 300)
    assert (result.affected_rows, result.tagged_rows, result.untagged_rows) == (4, 5, 1)
    assert result.headline == "500 of 900 sessions (55.55%)"
    assert (
        fixes_csv(result.groups)
        == (
            HEADER + "utm_source,value,fb,facebook,ALIAS,95,T09,1,200\n"
            "utm_source,value,Google,google,NORMALISE,100,T04,2,150\n"
            "pair,pair,newsletter/cpc,,NONE,0,T10,1,150\n"
        ).encode()
    )
    table = {code: (r, s) for code, r, s in result.code_table}
    assert table["T04"] == (2, 150)
    assert table["T09"] == (1, 200)
    assert table["T10"] == (1, 150)
    assert table["T01"] == (0, 0)
    assert [c for c, _, _ in result.code_table] == [f"T{n:02d}" for n in range(1, 12)]


def test_duplicate_keys_count_a_row_once(rules: Rules) -> None:
    # k1: UTM_Source twice -> utm_source T02 (first value google, EXACT 100), and two identical
    #     key:UTM_Source T03 findings (NORMALISE utm_source 100) that must count as one row (D-044).
    # k2: utm_source twice -> utm_source T02 raw google. k3 clean.
    # Groups: (utm_source, google) rows 2 sessions 15; (key:UTM_Source) rows 1 sessions 10.
    # Headline: 15 of 22 -> floor(150000 / 22) = 6818 bps -> 68.18%.
    result = audit(
        rows(
            (f"{U}UTM_Source=google&UTM_Source=bing&utm_medium=cpc&utm_campaign={CAMP}", 10),
            (f"{U}utm_source=google&utm_source=bing&utm_medium=cpc&utm_campaign={CAMP}", 5),
            (f"{U}{OK}", 7),
        ),
        rules,
    )
    assert (
        fixes_csv(result.groups)
        == (
            HEADER + "utm_source,value,google,google,EXACT,100,T02,2,15\n"
            "key:UTM_Source,key,UTM_Source,utm_source,NORMALISE,100,T03,1,10\n"
        ).encode()
    )
    assert result.headline == "15 of 22 sessions (68.18%)"
    assert dict((c, (r, s)) for c, r, s in result.code_table)["T03"] == (1, 10)


def test_codes_are_the_union_over_rows(rules: Rules) -> None:
    # Google alone -> T04; Google then bing -> T02 + T04. Same (slot, field, raw): one line, codes T02;T04.
    result = audit(
        rows(
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 3),
            (f"{U}utm_source=Google&utm_source=bing&utm_medium=cpc&utm_campaign={CAMP}", 4),
        ),
        rules,
    )
    assert (
        fixes_csv(result.groups)
        == (HEADER + "utm_source,value,Google,google,NORMALISE,100,T02;T04,2,7\n").encode()
    )


def test_absent_and_empty_are_separate_lines(rules: Rules) -> None:
    # Medium key missing -> raw (absent); medium= -> raw "". Both T01 NONE 0, 9 sessions; (absent) first.
    result = audit(
        rows(
            (f"{U}utm_source=google&utm_medium=&utm_campaign={CAMP}", 9),
            (f"{U}utm_source=google&utm_campaign={CAMP}", 9),
        ),
        rules,
    )
    assert (
        fixes_csv(result.groups)
        == (
            HEADER + "utm_medium,value,(absent),,NONE,0,T01,1,9\nutm_medium,value,,,NONE,0,T01,1,9\n"
        ).encode()
    )


def test_no_tagged_rows_is_n_a(rules: Rules) -> None:
    result = audit(rows((f"{U}ref=a", 5)), rules)
    assert result.headline == "0 of 0 sessions (n/a)"
    assert fixes_csv(result.groups) == HEADER.encode()


def _write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "export.csv"
    p.write_bytes(text.encode("utf-8"))
    return p


EXPORT_HEAD = ",".join(EXPORT_HEADER) + "\n"


def test_load_export_reads_rows(tmp_path: Path) -> None:
    p = _write(tmp_path, EXPORT_HEAD + f'r1,2026-11-01,"{U}{OK}",12\nr2,anything,,0\n')
    assert load_export(p) == [
        ExportRow("r1", "2026-11-01", f"{U}{OK}", 12),
        ExportRow("r2", "anything", "", 0),  # date is carried, not checked; empty URL is untagged (D-043)
    ]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("r1,2026-11-01,u,-1\n", "line 2: row r1: sessions"),
        ("r1,2026-11-01,u,1.5\n", "sessions"),
        ("r1,2026-11-01,u,\n", "sessions"),
        ("r1,2026-11-01,u, 3\n", "sessions"),
        ("r1,2026-11-01,u,\uff13\n", "sessions"),  # fullwidth digit three
        (",2026-11-01,u,3\n", "row_id is empty"),
        ("r1,2026-11-01,u,3\nr1,2026-11-02,u,4\n", "duplicate row_id 'r1'"),
        ("r1,2026-11-01,u\n", "expected 4 fields"),
    ],
)
def test_load_export_contract_errors(tmp_path: Path, body: str, message: str) -> None:
    with pytest.raises(InputError, match=message):
        load_export(_write(tmp_path, EXPORT_HEAD + body))


def test_load_export_header(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="header"):
        load_export(_write(tmp_path, "row_id,date,url,sessions\n"))


def test_cli_audit_writes_fixes_and_summary(tmp_path: Path) -> None:
    p = _write(
        tmp_path, EXPORT_HEAD + f"r1,2026-11-01,{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP},4\n"
    )
    out = tmp_path / "out"
    result = runner.invoke(app, ["audit", str(p), "--out", str(out), *R])
    assert result.exit_code == 0
    assert (out / "fixes.csv").read_bytes() == (
        HEADER + "utm_source,value,Google,google,NORMALISE,100,T04,1,4\n"
    ).encode()
    assert "affected: 4 of 4 sessions (100.00%)" in result.stdout
    assert "not measured precision" in result.stdout
    assert "synthetic" in result.stdout


def test_cli_audit_bad_input_exits_2(tmp_path: Path) -> None:
    p = _write(tmp_path, "nope\n")
    out = tmp_path / "out"
    result = runner.invoke(app, ["audit", str(p), "--out", str(out), *R])
    assert result.exit_code == 2
    assert result.stderr.startswith("error:")
    assert not out.exists()


def test_cli_audit_is_byte_identical_on_the_fixture(tmp_path: Path) -> None:
    outs = []
    for name in ("one", "two"):
        out = tmp_path / name
        result = runner.invoke(app, ["audit", str(FIXTURES / "export.csv"), "--out", str(out), *R])
        assert result.exit_code == 0
        outs.append(((out / "fixes.csv").read_bytes(), result.stdout.replace(str(out), "OUT")))
    assert outs[0] == outs[1]


def test_cli_audit_out_is_a_file_exits_2(tmp_path: Path) -> None:
    p = _write(tmp_path, EXPORT_HEAD + f"r1,2026-11-01,{U}{OK},4\n")
    result = runner.invoke(app, ["audit", str(p), "--out", str(p), *R])
    assert result.exit_code == 2
    assert result.stderr.startswith("error:")
