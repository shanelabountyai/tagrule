"""Synthetic export generator, PRD section 8 (TR-10). The committed fixtures must regenerate byte for byte."""

import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

from conftest import FIXTURES, ROOT, RULES_PATH
from tagrule.build import build_link, load_briefs
from tagrule.rules import Rules

TOOL = ROOT / "tools" / "build_export.py"
SEED = "20261212"
# PRD 8 table: rows per defect type (inputs chosen for coverage, D-019).
EXPECTED_COUNTS = {
    "D1": 36,
    "D2": 18,
    "D3": 24,
    "D4": 24,
    "D5": 18,
    "D6": 12,
    "D7": 18,
    "D8": 12,
    "D9": 6,
    "D10": 12,
    "D11": 6,
    "D12": 24,
    "clean": 150,
}


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(TOOL), *args], capture_output=True, text=True, check=False, cwd=ROOT
    )


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_briefs_are_24_and_all_build_ok(rules: Rules) -> None:
    briefs = load_briefs(FIXTURES / "briefs.csv")
    assert len(briefs) == 24
    assert [build_link(b, rules).status for b in briefs] == ["OK"] * 24


def test_regenerates_byte_identical(tmp_path: Path) -> None:
    result = _run("--seed", SEED, "--out", str(tmp_path))
    assert result.returncode == 0, result.stderr
    for name in ("export.csv", "answer_key.csv"):
        assert (tmp_path / name).read_bytes() == (FIXTURES / name).read_bytes(), name


def test_check_mode_passes_on_committed_fixtures() -> None:
    result = _run("--seed", SEED, "--check")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "2 of 2 files byte-identical" in result.stdout


def test_check_mode_fails_on_a_changed_file(tmp_path: Path) -> None:
    assert _run("--seed", SEED, "--out", str(tmp_path)).returncode == 0
    (tmp_path / "export.csv").write_bytes((tmp_path / "export.csv").read_bytes() + b"x")
    result = _run("--seed", SEED, "--out", str(tmp_path), "--check")
    assert result.returncode == 1
    assert "DIFFERS" in result.stdout


def test_other_seed_gives_other_export(tmp_path: Path) -> None:
    assert _run("--seed", "1", "--out", str(tmp_path)).returncode == 0
    assert (tmp_path / "export.csv").read_bytes() != (FIXTURES / "export.csv").read_bytes()


def test_counts_match_section_8() -> None:
    key = _rows(FIXTURES / "answer_key.csv")
    assert Counter(r["defect"] for r in key) == EXPECTED_COUNTS
    assert sum(EXPECTED_COUNTS.values()) == 360


def test_export_shape(rules: Rules) -> None:
    export = _rows(FIXTURES / "export.csv")
    key = _rows(FIXTURES / "answer_key.csv")
    briefs = load_briefs(FIXTURES / "briefs.csv")
    assert [r["row_id"] for r in export] == [f"r{i:04d}" for i in range(1, 361)]
    assert [r["row_id"] for r in key] == [r["row_id"] for r in export]
    for i, (row, answer) in enumerate(zip(export, key, strict=True)):
        assert row["date"] == f"2026-11-{i % 30 + 1:02d}"
        assert 1 <= int(row["sessions"]) <= 400
        brief = briefs[i % 24]
        assert row["landing_page_url"].startswith(brief.base_url.split("?")[0].split("#")[0])
        if answer["defect"] == "clean":
            assert row["landing_page_url"] == build_link(brief, rules).url
            assert answer["slot"] == ""
        if answer["defect"] == "D12":
            assert row["landing_page_url"] == brief.base_url


def test_answer_key_slots() -> None:
    allowed = {
        "D1": {"utm_source", "utm_medium", "utm_campaign"},
        "D2": {"utm_source", "utm_medium", "utm_campaign"},
        "D3": {"utm_medium", "utm_campaign"},
        "D4": {"utm_source", "utm_medium", "utm_campaign"},
        "D5": {"utm_source", "utm_medium"},
        "D6": {"utm_source"},
        "D7": {"utm_source", "utm_medium", "utm_campaign"},
        "D8": {"utm_source", "utm_medium", "utm_campaign"},
        "D9": {"utm_source"},
        "D10": {"pair"},
        "D11": {"utm_campaign"},
        "D12": {""},
        "clean": {""},
    }
    for r in _rows(FIXTURES / "answer_key.csv"):
        assert r["slot"] in allowed[r["defect"]], r


def test_bad_rules_exit_2(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: 2\n", encoding="utf-8")
    result = _run("--seed", SEED, "--out", str(tmp_path), "--rules", str(bad))
    assert result.returncode == 2
    assert result.stderr.startswith("error:")
    assert RULES_PATH.exists()


def test_each_defect_row_has_exactly_its_expected_codes(rules: Rules) -> None:
    # Review 2026-12-15: PRD 8 "at most one injected defect per row" and the expected-codes column.
    # Each row's findings, as (slot, code) with key slots shown as "key", must equal the expected set.
    from tagrule.checks import Untagged, check_url

    expected = {
        "D1": "T04",
        "D2": "T05",
        "D3": "T06",
        "D5": "T09",
        "D6": "T08",
        "D7": "T01",
        "D9": "T02",
        "D10": "T10",
        "D11": "T11",
    }
    export = _rows(FIXTURES / "export.csv")
    key = _rows(FIXTURES / "answer_key.csv")
    for row, answer in zip(export, key, strict=True):
        result = check_url(row["landing_page_url"], rules)
        defect, slot = answer["defect"], answer["slot"]
        if defect == "D12":
            assert isinstance(result, Untagged), row
            continue
        assert not isinstance(result, Untagged), row
        got = {("key" if f.field == "key" else f.slot, c) for f in result for c in f.codes}
        if defect == "clean":
            want: set[tuple[str, str]] = set()
        elif defect == "D4":
            want = {(slot, "T11" if slot == "utm_campaign" else "T08")}
        elif defect == "D8":
            want = {(slot, "T01"), ("key", "T03")}
        else:
            want = {(slot, expected[defect])}
        assert got == want, row
        if defect == "D6":
            assert result[0].proposal.method == "UNMAPPED", row
