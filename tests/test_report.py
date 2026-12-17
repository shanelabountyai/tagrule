"""report.html, PRD 3.7 and 9 (TR-12). Expected numbers are the hand-derived 6-row export of test_audit.py."""

import html
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from conftest import ROOT, RULES_PATH
from tagrule.audit import AuditResult, ExportRow, audit
from tagrule.cli import app
from tagrule.report import METHOD_LEGEND, NOT_VERIFIED, ReportInputs, render_report, visible
from tagrule.rules import Rules

U = "https://shop.example.com/p?"
RULES = ["--rules", str(RULES_PATH)]
CAMP = "202611_na_atlas_leadgen"
INPUTS = ReportInputs(
    export_name="export.csv",
    export_sha256="0" * 64,
    rules_name="taxonomy.yaml",
    rules_hash="f" * 64,
    version="0.1.0",
)
SECTIONS = [
    "1. Run inputs",
    "2. Headline",
    "3. Findings by check code",
    "4. Fix list",
    "5. Variant clusters",
    "6. Method legend",
    "7. Not verified",
]


def rows(*items: tuple[str, int]) -> list[ExportRow]:
    return [ExportRow(f"a{i + 1}", "2026-11-01", url, s) for i, (url, s) in enumerate(items)]


def six_rows(rules: Rules) -> AuditResult:
    # Same rows and derivation as tests/test_audit.py::test_hand_derived_six_row_export:
    # n = 900 tagged sessions, k = 500 affected, 5555 bps; 4 of 5 tagged rows; 300 untagged in 1 row.
    return audit(
        rows(
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 100),
            (f"{U}utm_source=Google&utm_medium=cpc&utm_campaign={CAMP}", 50),
            (f"{U}utm_source=fb&utm_medium=paid-social&utm_campaign={CAMP}", 200),
            (f"{U}ref=home", 300),
            (f"{U}utm_source=google&utm_medium=cpc&utm_campaign={CAMP}", 400),
            (f"{U}utm_source=newsletter&utm_medium=cpc&utm_campaign={CAMP}", 150),
        ),
        rules,
    )


def text(page: bytes) -> str:
    """The page as a reader sees it: tags removed, entities decoded, whitespace collapsed."""
    s = re.sub(r"<style>.*?</style>", " ", page.decode("utf-8"), flags=re.S)
    s = re.sub(r"</?code>", "", s)  # inline: no space around code spans
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def section(page: bytes, number: int) -> str:
    """Reader text of one numbered section."""
    parts = re.split(r"<h2[^>]*>", page.decode("utf-8"))
    return text(parts[number].encode())


def test_sections_are_prd_9_in_order(rules: Rules) -> None:
    page = render_report(six_rows(rules), INPUTS)
    headings = [html.unescape(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", page.decode())]
    assert headings == SECTIONS


def test_run_inputs_name_the_files_without_a_path_or_clock(rules: Rules) -> None:
    s = section(render_report(six_rows(rules), INPUTS), 1)
    for want in ("export.csv", "0" * 64, "taxonomy.yaml", "f" * 64, "0.1.0", "Fake suggestions off"):
        assert want in s
    assert "/" not in s.replace("n/a", "")


def test_headline_rows_and_untagged(rules: Rules) -> None:
    s = section(render_report(six_rows(rules), INPUTS), 2)
    assert "500 of 900 sessions (55.55%)" in s
    assert "4 of 5 tagged rows" in s
    assert "300 sessions in 1 row" in s
    assert "not in the share" in s


def test_per_code_table_has_all_eleven_codes(rules: Rules) -> None:
    page = render_report(six_rows(rules), INPUTS)
    s = section(page, 3)
    assert "T04 CASING 2 150" in s
    assert "T09 ALIAS 1 200" in s
    assert "T10 PAIR 1 150" in s
    assert "T01 MISSING 0 0" in s
    assert re.findall(r"T(\d\d) [A-Z_]+ \d+ \d+", s) == [f"{n:02d}" for n in range(1, 12)]


def test_fix_list_is_the_fixes_csv_lines_in_order(rules: Rules) -> None:
    s = section(render_report(six_rows(rules), INPUTS), 4)
    assert "showing 3 of 3 lines" in s
    assert "do not add up to the headline" in s
    fb = s.index("fb facebook ALIAS")
    google = s.index("Google google NORMALISE")
    pair = s.index("newsletter/cpc (none) NONE")
    assert fb < google < pair
    assert "95 (fixed tier)" in s
    assert "T04 CASING" in s
    assert "fake model" not in s


def test_fix_list_is_capped_at_50(rules: Rules) -> None:
    # 55 distinct unknown sources -> 55 UNMAPPED groups; sessions 55..1 so the order is fixed.
    result = audit(
        rows(*[(f"{U}utm_source=zz{i:02d}x&utm_medium=cpc&utm_campaign={CAMP}", 55 - i) for i in range(55)]),
        rules,
    )
    assert len(result.groups) == 55
    page = render_report(result, INPUTS)
    s = section(page, 4)
    assert "showing 50 of 55 lines; the full list is fixes.csv" in s
    assert "zz49x" in s and "zz50x" not in s


def test_clusters_show_e57(rules: Rules) -> None:
    raws = ["202611_na_atlas_leadgen", "202611_NA_atlas_leadgen", "202611-na-atlas-leadgen", "%20" + CAMP]
    result = audit(rows(*[(f"{U}utm_source=google&utm_medium=cpc&utm_campaign={r}", 1) for r in raws]), rules)
    s = section(render_report(result, INPUTS), 5)
    assert f"utm_campaign {CAMP} 4 3" in s
    assert f"␠{CAMP}" in s


def test_no_clusters_says_so(rules: Rules) -> None:
    # One clean row: one raw value per slot, so no cluster (the six-row export has Google/google).
    result = audit(rows((f"{U}utm_source=google&utm_medium=cpc&utm_campaign={CAMP}", 1)), rules)
    s = section(render_report(result, INPUTS), 5)
    assert "No slot has two or more raw values" in s


def test_legend_lists_every_method_and_tier(rules: Rules) -> None:
    s = section(render_report(six_rows(rules), INPUTS), 6)
    assert [m for m, _, _ in METHOD_LEGEND] == [
        "EXACT",
        "NORMALISE",
        "ALIAS",
        "EDIT",
        "AMBIGUOUS",
        "UNMAPPED",
        "NONE",
    ]
    for method, tier, _ in METHOD_LEGEND:
        assert f"{method} {tier}" in s
    assert "not measured precision" in s
    assert "␠ marks a space" in s


def _prd_section_15() -> list[str]:
    prd = (ROOT / "docs" / "tagrule" / "PRD.md").read_text(encoding="utf-8")
    body = prd.split("## 15. Not verified\n", 1)[1].split("\n## ", 1)[0]
    return [line[2:] for line in body.splitlines() if line.startswith("- ")]


def test_not_verified_is_prd_15_verbatim(rules: Rules) -> None:
    assert list(NOT_VERIFIED) == _prd_section_15()
    s = section(render_report(six_rows(rules), INPUTS), 7)
    for bullet in NOT_VERIFIED:
        assert bullet.replace("`", "") in s
    assert "fixtures in the tagrule repository are synthetic" in s
    assert "describes only the export named in section 1" in s


def test_no_network_references_and_raw_values_are_escaped(rules: Rules) -> None:
    hostile = "%3Cscript%3Ealert(1)%3C%2Fscript%3E"
    result = audit(
        rows(
            (f"{U}utm_source={hostile}&utm_medium=cpc&utm_campaign={CAMP}", 5),
            (f"{U}utm_source=https%3A%2F%2Fevil.example.com%2Fx.js&utm_medium=cpc&utm_campaign={CAMP}", 4),
        ),
        rules,
    )
    page = render_report(result, INPUTS).decode("utf-8")
    lowered = page.lower()
    for banned in ("<script", "<link", "<img", "<iframe", "src=", "href=", "url(", "@import"):
        assert banned not in lowered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "https://evil.example.com/x.js" in text(page.encode())


def test_markup_basics(rules: Rules) -> None:
    page = render_report(six_rows(rules), INPUTS).decode("utf-8")
    assert page.startswith('<!doctype html>\n<html lang="en">')
    assert '<meta charset="utf-8">' in page
    assert page.count("<table") == page.count("<caption>")
    assert '<th scope="col">' in page
    assert "@media print" in page
    assert page.endswith("</html>\n")


def test_render_is_byte_identical(rules: Rules) -> None:
    assert render_report(six_rows(rules), INPUTS) == render_report(six_rows(rules), INPUTS)


@pytest.mark.parametrize(
    ("raw", "shown"),
    [
        (" google", "␠google"),
        ("a\tb", "a␉b"),
        ("x\r\n", "x␍␊"),
        ("<b>", "&lt;b&gt;"),
        (None, "(absent)"),
        ("", "(empty)"),
    ],
)
def test_visible(raw: str | None, shown: str) -> None:
    assert visible(raw) == shown


def test_report_module_reads_no_clock_environment_or_network() -> None:
    src = (ROOT / "src" / "tagrule" / "report.py").read_text(encoding="utf-8")
    for banned in (
        "import os",
        "import socket",
        "urllib",
        "datetime",
        "import time",
        "import random",
        "from os",
        "from time",
        "from random",
        "from socket",
        "from datetime",
        "os.environ",
        "getenv",
    ):
        assert banned not in src


def test_absent_raw_value_prints_absent(rules: Rules) -> None:
    result = audit(rows((f"{U}utm_source=google&utm_campaign={CAMP}", 7)), rules)
    s = section(render_report(result, INPUTS), 4)
    assert "utm_medium value (absent) (none) NONE" in s


def test_empty_export_is_n_a(rules: Rules) -> None:
    s = section(render_report(audit([], rules), INPUTS), 2)
    assert "0 of 0 sessions (n/a)" in s
    assert "0 of 0 tagged rows" in s


def test_committed_example_report_regenerates_byte_for_byte(tmp_path: Path) -> None:
    # D-063: docs/demo is the output of `tagrule audit fixtures/export.csv --out docs/demo --suggest fake`.
    result = CliRunner().invoke(
        app,
        ["audit", str(ROOT / "fixtures" / "export.csv"), "--out", str(tmp_path), "--suggest", "fake", *RULES],
    )
    assert result.exit_code == 0
    for name in ("report.html", "fixes.csv"):
        assert (tmp_path / name).read_bytes() == (ROOT / "docs" / "demo" / name).read_bytes(), name


def test_committed_example_headline(rules: Rules) -> None:
    # The numbers README and DEMO.md quote; they are computed by the audit, pinned here.
    s = section((ROOT / "docs" / "demo" / "report.html").read_bytes(), 2)
    assert "38969 of 69879 sessions (55.76%)" in s
    assert "186 of 336 tagged rows" in s
    assert "5535 sessions in 24 rows" in s


def test_whitespace_in_a_key_slot_is_drawn(rules: Rules) -> None:
    # D-057 applies to the slot column too: a key with a space inside shows ␠.
    result = audit(rows((f"{U}utm_source=google&utm_medium=cpc&utm_campaign={CAMP}&utm_%20x=1", 3)), rules)
    s = section(render_report(result, INPUTS), 4)
    assert "key:utm_␠x" in s
