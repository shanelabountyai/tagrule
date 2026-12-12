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


# Five-lens review 2026-12-12.
V1_HASH = "f3cda8ed56838ee2fc7329958a71df72ff43d293b3f49633e823243cd2f3495e"


def test_rules_hash_literal_is_pinned() -> None:
    # TR-07: a change to canonicalisation or to rules/taxonomy.yaml must change this literal on purpose.
    result = runner.invoke(app, ["rules-hash", *R])
    assert result.stdout.strip() == V1_HASH


def test_bad_rules_message_names_the_key_on_stderr(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    text = RULES_PATH.read_text(encoding="utf-8").replace("version: 1\n", "version: 2\n")
    bad.write_text(text, encoding="utf-8")
    result = runner.invoke(app, ["rules-hash", "--rules", str(bad)])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.startswith("error: version:")


def test_invalid_yaml_exits_2_without_traceback(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("params: [\n", encoding="utf-8")
    for args in (["rules-hash"], ["check-url", "https://x.example.com/?utm_source=a"]):
        result = runner.invoke(app, [*args, "--rules", str(bad)])
        assert result.exit_code == 2
        assert "invalid YAML" in result.stderr
        assert "Traceback" not in result.output
        assert result.exception is None or isinstance(result.exception, SystemExit)


def test_empty_url_exits_2() -> None:
    result = runner.invoke(app, ["check-url", "  ", *R])
    assert result.exit_code == 2
    assert result.stderr.strip() == "error: URL is empty"


def test_clean_line_is_exact() -> None:
    url = "https://shop.example.com/p?utm_source=google&utm_medium=cpc&utm_campaign=202611_na_atlas_leadgen"
    assert runner.invoke(app, ["check-url", url, *R]).stdout == "OK: no findings\n"


def test_absent_raw_and_detail_list() -> None:
    url = "https://shop.example.com/p?utm_source=google&utm_source=x,%20y&utm_source=z&utm_campaign=202611_na_atlas_leadgen"
    out = runner.invoke(app, ["check-url", url, *R]).stdout
    assert "utm_source: T02 DUPLICATE | raw='google' -> google [EXACT 100] detail=['x, y', 'z']" in out
    assert "utm_medium: T01 MISSING | raw=(absent) -> (none) [NONE 0]" in out
    assert out.endswith("N is the confidence, a fixed tier by method, not measured precision\n")
