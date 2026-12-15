"""tagrule eval: manifest check, every golden case, recall per defect type (TR-11, D-046)."""

import hashlib
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from conftest import FIXTURES, RULES_PATH
from tagrule.audit import ExportRow, load_export
from tagrule.build import load_briefs
from tagrule.checks import check_url
from tagrule.cli import app
from tagrule.csvio import InputError
from tagrule.evaluate import RecallLine, load_answer_key, recall
from tagrule.golden import ManifestError, run_golden, verify_manifest
from tagrule.rules import Rules

runner = CliRunner()
R = ["--rules", str(RULES_PATH)]


def _copy_fixtures(tmp_path: Path) -> Path:
    dest = tmp_path / "fixtures"
    shutil.copytree(FIXTURES, dest)
    return dest


def test_manifest_matches_committed_golden_files() -> None:
    names = verify_manifest(FIXTURES / "golden")
    assert names == ["examples.yaml", "phase2.yaml"]


def test_all_63_golden_cases_match(rules: Rules) -> None:
    results = run_golden(FIXTURES / "golden", rules)
    assert [r.case_id for r in results] == [f"E-{n:02d}" for n in range(1, 64)]
    assert [r.case_id for r in results if not r.ok] == []


def test_manifest_mismatch_is_refused(tmp_path: Path) -> None:
    fx = _copy_fixtures(tmp_path)
    p = fx / "golden" / "phase2.yaml"
    p.write_bytes(p.read_bytes() + b"\n# edited\n")
    with pytest.raises(ManifestError, match=r"phase2\.yaml"):
        verify_manifest(fx / "golden")
    result = runner.invoke(app, ["eval", "--fixtures", str(fx), *R])
    assert result.exit_code == 2
    assert "phase2.yaml" in result.stderr


def test_missing_manifest_is_refused(tmp_path: Path) -> None:
    fx = _copy_fixtures(tmp_path)
    (fx / "golden" / "MANIFEST.json").unlink()
    with pytest.raises(ManifestError):
        verify_manifest(fx / "golden")


def test_a_planted_difference_exits_1(tmp_path: Path) -> None:
    # Change E-58's expected URL and re-hash, as a stand-in for a code regression: eval must report it.
    fx = _copy_fixtures(tmp_path)
    p = fx / "golden" / "phase2.yaml"
    p.write_text(
        p.read_text(encoding="utf-8").replace("/atlas?utm_source=google", "/atlas?utm_source=bing", 1)
    )
    manifest = json.loads((fx / "golden" / "MANIFEST.json").read_text(encoding="utf-8"))
    manifest["files"]["phase2.yaml"] = hashlib.sha256(p.read_bytes()).hexdigest()
    (fx / "golden" / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = runner.invoke(app, ["eval", "--fixtures", str(fx), *R])
    assert result.exit_code == 1
    assert "E-58 DIFFERS" in result.stdout
    assert "63 cases / 62 match / 1 differ" in result.stdout


def test_cli_eval_prints_totals_and_recall() -> None:
    result = runner.invoke(app, ["eval", "--fixtures", str(FIXTURES), *R])
    assert result.exit_code == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    assert "63 cases / 63 match / 0 differ" in lines
    assert sum(1 for line in lines if line.endswith(" match") and line.startswith("E-")) == 63
    for defect in [f"D{n}" for n in range(1, 13)]:
        assert any(line.startswith(f"{defect} ") and " of " in line for line in lines), defect
    assert any(line.startswith("clean: ") for line in lines)
    assert any("not a claim" in line for line in lines)


def _recall(rules: Rules, export: list[ExportRow] | None = None) -> dict[str, RecallLine]:
    rows = export if export is not None else load_export(FIXTURES / "export.csv")
    key = load_answer_key(FIXTURES / "answer_key.csv")
    return {x.defect: x for x in recall(key, rows, load_briefs(FIXTURES / "briefs.csv"), rules)}


def test_recall_counts_add_up(rules: Rules) -> None:
    by = _recall(rules)
    # n per defect is the PRD 8 input count; k is measured and only bounded here.
    assert {d: line.total for d, line in by.items()} == {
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
    for line in by.values():
        assert 0 <= line.flagged <= line.total
        if line.proposals is not None:
            assert 0 <= line.proposals <= line.total
    assert {d for d, line in by.items() if line.proposals is not None} == {
        "D1",
        "D2",
        "D3",
        "D4",
        "D5",
        "D8",
        "D9",
    }


def test_recall_is_measured_not_assumed(rules: Rules) -> None:
    # Swap the first D1 row's URL for a clean URL: the audit no longer flags it, so k drops by one,
    # and the proposal count drops too. The answer key alone cannot make the eval pass.
    key = load_answer_key(FIXTURES / "answer_key.csv")
    export = load_export(FIXTURES / "export.csv")
    first_d1 = next(row_id for row_id, defect, _ in key if defect == "D1")
    clean_url = next(r.url for r in export if check_url(r.url, rules) == [])
    planted = [replace(r, url=clean_url) if r.row_id == first_d1 else r for r in export]
    before, after = _recall(rules), _recall(rules, planted)
    assert after["D1"].flagged == before["D1"].flagged - 1
    assert after["D1"].proposals == (before["D1"].proposals or 0) - 1


def test_answer_key_must_align_with_export(rules: Rules) -> None:
    key = load_answer_key(FIXTURES / "answer_key.csv")
    export = load_export(FIXTURES / "export.csv")
    with pytest.raises(InputError, match="row ids"):
        recall(key, export[1:], load_briefs(FIXTURES / "briefs.csv"), rules)


def test_answer_key_contract(tmp_path: Path) -> None:
    p = tmp_path / "k.csv"
    p.write_text("row_id,defect,slot\nr0001,D99,\n", encoding="utf-8")
    with pytest.raises(InputError, match="D99"):
        load_answer_key(p)
