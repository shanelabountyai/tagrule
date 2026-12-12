"""TR-07: check-url and rules-hash from the CLI."""

from pathlib import Path

from typer.testing import CliRunner

from conftest import RULES_PATH
from tagrule.cli import app
from tagrule.rules import load_rules, rules_hash

runner = CliRunner()
R = ["--rules", str(RULES_PATH)]


def test_rules_hash_matches_library() -> None:
    result = runner.invoke(app, ["rules-hash", *R])
    assert result.exit_code == 0
    assert result.stdout.strip() == rules_hash(load_rules(RULES_PATH))


def test_check_url_clean_exits_0() -> None:
    url = "https://shop.example.com/p?utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen"
    result = runner.invoke(app, ["check-url", url, *R])
    assert result.exit_code == 0
    assert "OK" in result.stdout


def test_check_url_untagged_exits_0() -> None:
    result = runner.invoke(app, ["check-url", "https://shop.example.com/p?ref=home", *R])
    assert result.exit_code == 0
    assert "UNTAGGED" in result.stdout


def test_check_url_findings_exit_1() -> None:
    url = (
        "https://shop.example.com/p?utm_source=fb&utm_medium=paid-social&utm_campaign=202611_na_atlas_leadgen"
    )
    result = runner.invoke(app, ["check-url", url, *R])
    assert result.exit_code == 1
    assert "utm_source: T09 ALIAS" in result.stdout
    assert "facebook [ALIAS 95]" in result.stdout
    assert "not measured precision" in result.stdout


def test_bad_rules_exit_2(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: 2\n", encoding="utf-8")
    result = runner.invoke(app, ["check-url", "https://x.example.com/?utm_source=a", "--rules", str(bad)])
    assert result.exit_code == 2
