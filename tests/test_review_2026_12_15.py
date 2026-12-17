"""Independent pre-merge review of the Phase 2 PR, 2026-12-15 (D-070 onward).

Each test here failed on phase-2 head 1ffbc71 before its fix, except the coverage tests marked as such,
which pin behaviour that was already right but that no test caught when the code was mutated.
"""

import csv
import io
import json
import os
import shutil
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from conftest import FIXTURES, ROOT, RULES_PATH
from tagrule.audit import EXPORT_HEADER, ExportRow, audit, fixes_csv, load_export
from tagrule.build import build_link, load_briefs, write_links
from tagrule.cli import app
from tagrule.csvio import InputError, csv_bytes, safe_cell, write_bytes_atomic
from tagrule.evaluate import _judge
from tagrule.golden import ManifestError, run_golden, verify_manifest
from tagrule.rules import Rules

runner = CliRunner()
R = ["--rules", str(RULES_PATH)]
U = "https://shop.example.com/p?"
CAMP = "202611_na_atlas_leadgen"
OK = f"utm_source=google&utm_medium=cpc&utm_campaign={CAMP}"
BRIEF_HEAD = "brief_id,base_url,source,medium,date,region,product,objective,content,term\n"
EXPORT_HEAD = ",".join(EXPORT_HEADER) + "\n"


def rows(*items: tuple[str, int]) -> list[ExportRow]:
    return [ExportRow(f"a{i + 1}", "2026-11-01", url, s) for i, (url, s) in enumerate(items)]


def _cells(data: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))


def _no_traceback(result: object) -> None:
    out = getattr(result, "stdout", "") + getattr(result, "stderr", "")
    assert "Traceback" not in out
    assert getattr(result, "exception", None) is None or isinstance(result.exception, SystemExit)  # type: ignore[attr-defined]


# --- MUST-FIX 1: spreadsheet formula injection (D-070) ---------------------------------------------


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("=1+1", "'=1+1"),
        ("+1", "'+1"),
        ("-2", "'-2"),
        ("@SUM(1)", "'@SUM(1)"),
        ("\t=1", "'\t=1"),
        ("\r=1", "'\r=1"),
        ("google", "google"),
        ("", ""),
        ("a=1", "a=1"),
        ("https://x.example.com/?a=-1", "https://x.example.com/?a=-1"),
    ],
)
def test_safe_cell(cell: str, expected: str) -> None:
    assert safe_cell(cell) == expected


def test_csv_bytes_neutralises_every_cell() -> None:
    assert csv_bytes(["h"], [["=1"], ["ok"]]) == b"h\n'=1\nok\n"


def test_fixes_csv_raw_values_cannot_run_as_formulas(rules: Rules) -> None:
    # Decoded raw values: =HYPERLINK(...), +1, -2, @SUM(1), TAB=1, CR=1 and a key starting with TAB.
    result = audit(
        rows(
            (f"{U}utm_source=%3DHYPERLINK(%22http://x.example.com%22)&utm_medium=cpc&utm_campaign={CAMP}", 6),
            (f"{U}utm_source=google&utm_medium=%2B1&utm_campaign={CAMP}", 5),
            (f"{U}utm_source=google&utm_medium=cpc&utm_campaign=-2", 4),
            (f"{U}{OK}&utm_content=@SUM(1)", 3),
            (f"{U}{OK}&utm_term=%09=1", 2),
            (f"{U}{OK}&utm_content=%0D=1&%09utm_x=1", 1),
        ),
        rules,
    )
    raws = [row[2] for row in _cells(fixes_csv(result.groups))[1:]]
    assert raws, "expected findings"
    for raw in raws:
        assert raw[:1] not in ("=", "+", "-", "@", "\t", "\r"), raw
    assert '\'=HYPERLINK("http://x.example.com")' in raws
    assert "'-2" in raws


def test_links_csv_cells_cannot_run_as_formulas(tmp_path: Path, rules: Rules) -> None:
    from tagrule.build import Brief

    def b(brief_id: str, base: str) -> Brief:
        return Brief(brief_id, base, "google", "cpc", "202611", "na", "atlas", "leadgen", "", "")

    out = tmp_path / "links.csv"
    write_links(
        out,
        [
            build_link(b('=HYPERLINK("http://x.example.com")', "https://x.example.com/p"), rules),
            build_link(b("b2", "@SUM(1)"), rules),
        ],
    )
    cells = _cells(out.read_bytes())[1:]
    assert cells[0][0] == '\'=HYPERLINK("http://x.example.com")'
    assert cells[1][2].startswith("'@SUM(1)?utm_source=google")


# --- MUST-FIX 2: huge sessions values (D-071) -------------------------------------------------------


def _export(tmp_path: Path, body: str, name: str = "export.csv") -> Path:
    p = tmp_path / name
    p.write_text(EXPORT_HEAD + body, encoding="utf-8")
    return p


def test_sessions_of_18_digits_load(tmp_path: Path) -> None:
    (row,) = load_export(_export(tmp_path, f"r1,2026-11-01,{U}{OK},{'9' * 18}\n"))
    assert row.sessions == 10**18 - 1


@pytest.mark.parametrize("digits", [19, 4301, 5000])
def test_sessions_over_18_digits_refused(tmp_path: Path, digits: int) -> None:
    p = _export(tmp_path, f"r1,2026-11-01,{U}{OK},{'9' * digits}\n")
    with pytest.raises(InputError, match=r"r1.*at most 18 digits"):
        load_export(p)
    result = runner.invoke(app, ["audit", str(p), "--out", str(tmp_path / "o"), *R])
    assert result.exit_code == 2
    assert result.stderr.startswith("error:")
    _no_traceback(result)
    assert not (tmp_path / "o").exists()


# --- MUST-FIX 3 and 4: an output path that is an input file (D-072) ----------------------------------


def _briefs(tmp_path: Path) -> Path:
    p = tmp_path / "briefs.csv"
    p.write_text(BRIEF_HEAD + "b1,https://shop.example.com/p,google,cpc,202611,na,atlas,leadgen,,\n")
    return p


def test_build_refuses_to_overwrite_its_briefs(tmp_path: Path) -> None:
    briefs = _briefs(tmp_path)
    before = briefs.read_bytes()
    (tmp_path / "sub").mkdir()
    (tmp_path / "link.csv").symlink_to(briefs)
    os.link(briefs, tmp_path / "hard.csv")
    for out in (briefs, tmp_path / "sub" / ".." / "briefs.csv", tmp_path / "link.csv", tmp_path / "hard.csv"):
        result = runner.invoke(app, ["build", str(briefs), "--out", str(out), *R])
        assert result.exit_code == 2, out
        assert "is an input file" in result.stderr
        _no_traceback(result)
        assert briefs.read_bytes() == before


def test_build_refuses_to_overwrite_its_rules(tmp_path: Path) -> None:
    rules = tmp_path / "r.yaml"
    shutil.copy(RULES_PATH, rules)
    before = rules.read_bytes()
    result = runner.invoke(app, ["build", str(_briefs(tmp_path)), "--out", str(rules), "--rules", str(rules)])
    assert result.exit_code == 2
    assert "is an input file" in result.stderr
    assert rules.read_bytes() == before


def test_audit_refuses_to_overwrite_its_export_or_rules(tmp_path: Path) -> None:
    d = tmp_path / "d"
    d.mkdir()
    export = _export(d, f"r1,2026-11-01,{U}{OK},5\n", name="fixes.csv")
    before = export.read_bytes()
    for out in (d, d / "x" / ".."):
        result = runner.invoke(app, ["audit", str(export), "--out", str(out), *R])
        assert result.exit_code == 2
        assert "is an input file" in result.stderr
        assert export.read_bytes() == before
    e2 = _export(tmp_path, f"r1,2026-11-01,{U}{OK},5\n")
    rules = tmp_path / "r" / "fixes.csv"
    rules.parent.mkdir()
    shutil.copy(RULES_PATH, rules)
    result = runner.invoke(app, ["audit", str(e2), "--out", str(rules.parent), "--rules", str(rules)])
    assert result.exit_code == 2
    assert rules.read_bytes() == RULES_PATH.read_bytes()


# --- MUST-FIX 5 and SHOULD-FIX: eval manifest and golden files (D-073) ------------------------------


def _fx(tmp_path: Path) -> Path:
    dest = tmp_path / "fixtures"
    shutil.copytree(FIXTURES, dest)
    return dest


def _set_manifest(fx: Path, value: object) -> None:
    (fx / "golden" / "MANIFEST.json").write_text(json.dumps(value), encoding="utf-8")


@pytest.mark.parametrize(
    "manifest",
    [
        {"files": ["examples.yaml"]},
        {"files": {"examples.yaml": 1}},
        {"files": {}},
        {"files": {"examples.yaml": "0" * 64}, "extra": 1},
    ],
)
def test_malformed_or_empty_manifest_exits_2(tmp_path: Path, manifest: object) -> None:
    fx = _fx(tmp_path)
    _set_manifest(fx, manifest)
    with pytest.raises(ManifestError):
        verify_manifest(fx / "golden")
    result = runner.invoke(app, ["eval", "--fixtures", str(fx), *R])
    assert result.exit_code == 2
    _no_traceback(result)


def test_a_golden_file_left_out_of_the_manifest_is_refused(tmp_path: Path) -> None:
    fx = _fx(tmp_path)
    m = json.loads((fx / "golden" / "MANIFEST.json").read_text(encoding="utf-8"))
    del m["files"]["phase2.yaml"]
    _set_manifest(fx, m)
    with pytest.raises(ManifestError, match=r"phase2\.yaml.*not listed"):
        verify_manifest(fx / "golden")


def test_a_listed_golden_file_that_is_missing_is_refused(tmp_path: Path) -> None:
    # Coverage: was already refused; no test pinned it.
    fx = _fx(tmp_path)
    (fx / "golden" / "phase2.yaml").unlink()
    with pytest.raises(ManifestError, match=r"phase2\.yaml"):
        verify_manifest(fx / "golden")


@pytest.mark.parametrize(
    "text",
    ["just a string\n", "normalise:\n  - {id: E-99, input: x}\n", "normalise: 3\n"],
)
def test_a_malformed_golden_case_exits_2(tmp_path: Path, rules: Rules, text: str) -> None:
    import hashlib

    fx = _fx(tmp_path)
    p = fx / "golden" / "phase2.yaml"
    p.write_text(text, encoding="utf-8")
    m = json.loads((fx / "golden" / "MANIFEST.json").read_text(encoding="utf-8"))
    m["files"]["phase2.yaml"] = hashlib.sha256(p.read_bytes()).hexdigest()
    _set_manifest(fx, m)
    with pytest.raises(ManifestError, match=r"phase2\.yaml"):
        run_golden(fx / "golden", rules)
    result = runner.invoke(app, ["eval", "--fixtures", str(fx), *R])
    assert result.exit_code == 2
    _no_traceback(result)


# --- SHOULD-FIX: no partial or clobbered output on a failed write (D-074) -------------------------


def test_atomic_write_leaves_the_old_file_on_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "links.csv"
    target.write_bytes(b"old\n")

    def boom(src: object, dst: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        write_bytes_atomic(target, b"new\n")
    assert target.read_bytes() == b"old\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["links.csv"]


def test_atomic_write_refuses_a_non_regular_target(tmp_path: Path) -> None:
    (tmp_path / "d").mkdir()
    with pytest.raises(OSError):
        write_bytes_atomic(tmp_path / "d", b"x")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["d"]
    assert (tmp_path / "d").is_dir()


# --- SHOULD-FIX: tools/build_export.py output-path failures (D-074) -------------------------------


def _gen(argv: list[str]) -> int:
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import build_export

        return int(build_export.main(argv))
    finally:
        sys.path.remove(str(ROOT / "tools"))


def test_generator_out_is_a_file_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = tmp_path / "f"
    f.write_text("x")
    assert _gen(["--seed", "1", "--out", str(f)]) == 2
    assert capsys.readouterr().err.startswith("error:")


def test_generator_writes_both_files_or_neither(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "answer_key.csv").mkdir()
    assert _gen(["--seed", "1", "--out", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("error:")
    assert not (tmp_path / "export.csv").exists()


def test_generator_check_on_a_directory_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "export.csv").mkdir()
    assert _gen(["--seed", "1", "--out", str(tmp_path), "--check"]) == 2
    assert capsys.readouterr().err.startswith("error:")


# --- Coverage: behaviour that was right but that a mutation of the code left untested -------------


def test_too_many_fields_is_a_contract_error(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="expected 4 fields, got 5"):
        load_export(_export(tmp_path, f"r1,2026-11-01,{U}{OK},5,extra\n"))
    p = tmp_path / "b.csv"
    p.write_text(BRIEF_HEAD + "b1,https://x.example.com,google,cpc,202611,na,atlas,leadgen,,,extra\n")
    with pytest.raises(InputError, match="expected 10 fields, got 11"):
        load_briefs(p)


def test_fixes_ties_sort_by_slot_order_not_insertion(rules: Rules) -> None:
    # Equal sessions (5 each). Inserted pair first, then key, then campaign, then source; D-044 order is
    # utm_source, utm_campaign, pair, key:... Within utm_source, raw ascending by code point:
    # "Bing" < "Google".
    result = audit(
        rows(
            (f"{U}utm_source=newsletter&utm_medium=cpc&utm_campaign={CAMP}", 5),
            (f"{U}{OK}&utm_x=1", 5),
            (f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202611_NA_atlas_leadgen", 5),
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 5),
            (f"{U}utm_source=Bing&utm_medium=cpc&utm_campaign={CAMP}", 5),
        ),
        rules,
    )
    assert [(g.slot, g.raw) for g in result.groups] == [
        ("utm_source", "Bing"),
        ("utm_source", "Google"),
        ("utm_campaign", "202611_NA_atlas_leadgen"),
        ("pair", "newsletter/cpc"),
        ("key:utm_x", "utm_x"),
    ]


def test_codes_union_does_not_depend_on_row_order(rules: Rules) -> None:
    # The T02 row first this time; the union is still T02;T04 (D-044).
    result = audit(
        rows(
            (f"{U}utm_source=Google&utm_source=bing&utm_medium=cpc&utm_campaign={CAMP}", 4),
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 3),
        ),
        rules,
    )
    (g,) = result.groups
    assert g.codes == ["T02", "T04"]


def test_clusters_use_valid_first_occurrence_values_of_tagged_rows(rules: Rules) -> None:
    # FB and fb normalise to fb: not vocab, so no cluster although there are two spellings (PRD 9.5).
    # Repeated source: only the first value (Google / google) counts, never the later Bing / bing.
    # Untagged rows add nothing.
    result = audit(
        rows(
            (f"{U}utm_source=FB&utm_medium=paid-social&utm_campaign={CAMP}", 1),
            (f"{U}utm_source=fb&utm_medium=paid-social&utm_campaign={CAMP}", 1),
            (f"{U}utm_source=Google&utm_source=Bing&utm_medium=cpc&utm_campaign={CAMP}", 1),
            (f"{U}utm_source=google&utm_source=bing&utm_medium=cpc&utm_campaign={CAMP}", 1),
            ("https://shop.example.com/p?ref=CPC", 1),
        ),
        rules,
    )
    assert [(c.slot, c.value, c.members) for c in result.clusters] == [
        ("utm_source", "google", ["Google", "google"]),
    ]


def test_t02_sessions_in_the_code_table(rules: Rules) -> None:
    result = audit(rows((f"{U}{OK}&utm_source=bing", 7), (f"{U}{OK}", 2)), rules)
    assert {c: (r, s) for c, r, s in result.code_table}["T02"] == (1, 7)


def _judge_url(rules: Rules, defect: str, slot: str, url: str) -> tuple[bool, bool]:
    from tagrule.checks import check_url

    original = {"utm_source": "google", "utm_medium": "cpc", "utm_campaign": CAMP}
    return _judge(defect, slot, check_url(url, rules), original)


@pytest.mark.parametrize(
    ("defect", "slot", "url", "expected"),
    [
        ("D1", "utm_source", f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", (True, True)),
        ("D1", "utm_source", f"{U}{OK}", (False, False)),
        ("D2", "utm_medium", f"{U}utm_source=google&utm_medium=%20cpc&utm_campaign={CAMP}", (True, True)),
        (
            "D3",
            "utm_campaign",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202611-na-atlas-leadgen",
            (True, True),
        ),
        ("D4", "utm_source", f"{U}utm_source=gogle&utm_medium=cpc&utm_campaign={CAMP}", (True, True)),
        (
            "D4",
            "utm_campaign",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlass_leadgen",
            (True, True),
        ),
        ("D4", "utm_campaign", f"{U}utm_source=gogle&utm_medium=cpc&utm_campaign={CAMP}", (False, False)),
        ("D5", "utm_source", f"{U}utm_source=adwords&utm_medium=cpc&utm_campaign={CAMP}", (True, True)),
        ("D6", "utm_source", f"{U}utm_source=tiktok&utm_medium=cpc&utm_campaign={CAMP}", (True, False)),
        ("D7", "utm_medium", f"{U}utm_source=google&utm_campaign={CAMP}", (True, False)),
        ("D8", "utm_campaign", f"{U}utm_source=google&utm_medium=cpc&utm_campain={CAMP}", (True, True)),
        ("D8", "utm_campaign", f"{U}utm_source=google&utm_medium=cpc", (False, False)),
        ("D9", "utm_source", f"{U}{OK}&utm_source=bing", (True, True)),
        ("D10", "pair", f"{U}utm_source=google&utm_medium=email&utm_campaign={CAMP}", (True, True)),
        (
            "D11",
            "utm_campaign",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202613_na_atlas_leadgen",
            (True, False),
        ),
        (
            "D11",
            "utm_campaign",
            f"{U}utm_source=google&utm_medium=cpc&utm_campaign=202611_xx_atlas_leadgen",
            (False, False),
        ),
        ("D12", "", "https://shop.example.com/p?ref=home", (True, False)),
        ("D12", "", f"{U}{OK}", (False, False)),
    ],
)
def test_judge_per_defect(
    rules: Rules, defect: str, slot: str, url: str, expected: tuple[bool, bool]
) -> None:
    # D-046, one hand-written row per defect type and some near misses. The second value is only read
    # for D1-D5, D8 and D9 (WITH_PROPOSAL); for D10 None == None is True and is not counted.
    assert _judge_url(rules, defect, slot, url) == expected


def test_recall_compares_with_the_row_own_brief(rules: Rules) -> None:
    # Row i uses brief i mod 24 (PRD 8). A key with one D1 row on brief 0 and one on brief 1:
    # both proposals must equal their own brief's value; comparing with the wrong brief would fail one.
    from tagrule.evaluate import recall

    briefs = load_briefs(FIXTURES / "briefs.csv")[:2]
    assert briefs[0].values()["utm_source"] != briefs[1].values()["utm_source"]
    export = [
        ExportRow(
            f"r{i}",
            "2026-11-01",
            build_link(b, rules).url.replace(
                f"utm_source={b.values()['utm_source']}", f"utm_source={b.values()['utm_source'].upper()}", 1
            ),
            1,
        )
        for i, b in enumerate(briefs)
    ]
    lines = {
        x.defect: x
        for x in recall([("r0", "D1", "utm_source"), ("r1", "D1", "utm_source")], export, briefs, rules)
    }
    assert (lines["D1"].flagged, lines["D1"].proposals) == (2, 2)


def test_clean_rows_count_rows_with_no_finding(rules: Rules) -> None:
    from tagrule.evaluate import recall

    briefs = load_briefs(FIXTURES / "briefs.csv")[:1]
    good = build_link(briefs[0], rules).url
    export = [
        ExportRow("r0", "d", good, 1),
        ExportRow("r1", "d", good, 1),
        ExportRow("r2", "d", good.replace("utm_medium=", "utm_medium=X"), 1),
    ]
    key = [("r0", "clean", ""), ("r1", "clean", ""), ("r2", "clean", "")]
    lines = {x.defect: x for x in recall(key, export, briefs, rules)}
    # Two of three rows have no finding; an inverted count would give 1 of 3.
    assert (lines["clean"].flagged, lines["clean"].total) == (2, 3)
