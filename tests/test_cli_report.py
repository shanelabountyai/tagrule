"""CLI for Phase 3: audit writes report.html, --suggest fake, the missing-rules hint (D-055, D-061, D-062)."""

import os
import socket
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from conftest import FIXTURES, RULES_PATH
from tagrule.audit import audit, load_export
from tagrule.cli import app
from tagrule.report import ReportInputs, render_report
from tagrule.rules import Rules
from tagrule.suggest import FakeModel, suggestions

runner = CliRunner()
R = ["--rules", str(RULES_PATH)]
EXPORT = FIXTURES / "export.csv"


def run_audit(out: Path, *extra: str, export: Path = EXPORT) -> Any:
    return runner.invoke(app, ["audit", str(export), "--out", str(out), *R, *extra])


def test_audit_writes_report_next_to_fixes(tmp_path: Path) -> None:
    result = run_audit(tmp_path / "out")
    assert result.exit_code == 0
    assert (tmp_path / "out" / "fixes.csv").is_file()
    page = (tmp_path / "out" / "report.html").read_text(encoding="utf-8")
    assert "<h1>tagrule audit report</h1>" in page
    assert f"report: {tmp_path / 'out' / 'report.html'}" in result.stdout
    assert "Fake suggestions</td><td>off" in page


def test_report_is_byte_identical_across_runs_dirs_and_path_spellings(tmp_path: Path) -> None:
    # Same bytes whatever the output directory and however the export path is spelled (D-056).
    a = run_audit(tmp_path / "a", "--suggest", "fake")
    b = run_audit(
        tmp_path / "b" / "deeper", "--suggest", "fake", export=FIXTURES / "golden" / ".." / "export.csv"
    )
    assert a.exit_code == b.exit_code == 0
    for name in ("report.html", "fixes.csv"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / "deeper" / name).read_bytes()


def test_suggest_fake_leaves_fixes_csv_unchanged(tmp_path: Path) -> None:
    plain = run_audit(tmp_path / "plain")
    fake = run_audit(tmp_path / "fake", "--suggest", "fake")
    assert plain.exit_code == fake.exit_code == 0
    assert (tmp_path / "plain" / "fixes.csv").read_bytes() == (tmp_path / "fake" / "fixes.csv").read_bytes()
    page = (tmp_path / "fake" / "report.html").read_text(encoding="utf-8")
    assert "fake model suggestion, not a real model</th>" in page
    assert (
        "fake suggestions: 8 groups, 4 in the report's top 50 (fake model, not a real model)" in fake.stdout
    )
    assert "fake suggestions" not in plain.stdout


@pytest.mark.parametrize("value", ["real", "claude", "", "FAKE"])
def test_suggest_other_values_exit_2_and_write_nothing(tmp_path: Path, value: str) -> None:
    result = run_audit(tmp_path / "out", "--suggest", value)
    assert result.exit_code == 2
    assert result.stderr.startswith("error: --suggest: only 'fake' is available")
    assert not (tmp_path / "out").exists()


def test_fake_run_reads_no_environment_and_opens_no_socket(
    rules: Rules, monkeypatch: pytest.MonkeyPatch
) -> None:
    # TR-13: the whole audit + fake suggestion + render path, with any environment read or socket refused.
    rows = load_export(EXPORT)

    class NoEnv(dict[str, str]):
        def __getitem__(self, key: str) -> str:
            raise AssertionError(f"environment read: {key}")

        def get(self, key: str, default: Any = None) -> Any:
            raise AssertionError(f"environment read: {key}")

    def no_socket(*args: object, **kwargs: object) -> None:
        raise AssertionError("socket opened")

    def no_getenv(*args: object, **kwargs: object) -> None:
        raise AssertionError("getenv called")

    monkeypatch.setattr(os, "environ", NoEnv())
    monkeypatch.setattr(os, "getenv", no_getenv)
    monkeypatch.setattr(socket, "socket", no_socket)
    result = audit(rows, rules)
    fake = suggestions(result.groups, rules, FakeModel())
    page = render_report(
        result, ReportInputs("export.csv", "0" * 64, "taxonomy.yaml", "f" * 64, "0.1.0"), fake
    )
    assert len(fake) == 8
    assert b"fake model suggestion, not a real model" in page


def test_fixture_export_has_eight_unmapped_groups_and_no_ambiguous(rules: Rules) -> None:
    # Pins the count quoted in docs/DEMO.md: 5 campaign DATE groups + podcast, quora, tiktok sources.
    groups = audit(load_export(EXPORT), rules).groups
    methods = [g.proposal.method for g in groups]
    assert (methods.count("UNMAPPED"), methods.count("AMBIGUOUS")) == (8, 0)


def test_missing_default_rules_says_how_to_fix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    for args in (
        ["rules-hash"],
        ["check-url", "https://shop.example.com/?utm_source=google"],
        ["audit", str(EXPORT), "--out", "out"],
    ):
        result = runner.invoke(app, args)
        assert result.exit_code == 2
        assert "run from the repository root or pass --rules PATH" in result.stderr


def test_explicit_missing_rules_has_no_hint(tmp_path: Path) -> None:
    result = runner.invoke(app, ["rules-hash", "--rules", str(tmp_path / "nope.yaml")])
    assert result.exit_code == 2
    assert result.stderr.startswith("error:")
    assert "repository root" not in result.stderr


def test_report_write_failure_names_the_report_path(tmp_path: Path) -> None:
    # report.html is a directory: exit 2 and the message names report.html, not the output directory.
    out = tmp_path / "out"
    (out / "report.html").mkdir(parents=True)
    result = run_audit(out)
    assert result.exit_code == 2
    assert result.stderr.startswith(f"error: {out / 'report.html'}: cannot write")


def test_cli_audit_with_fake_opens_no_socket(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TR-13 through the CLI itself (the environment is covered at library level above).
    def no_socket(*args: object, **kwargs: object) -> None:
        raise AssertionError("socket opened")

    monkeypatch.setattr(socket, "socket", no_socket)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sentinel-not-a-key")
    result = run_audit(tmp_path / "out", "--suggest", "fake")
    assert result.exit_code == 0
    page = (tmp_path / "out" / "report.html").read_text(encoding="utf-8")
    assert "sentinel-not-a-key" not in page and "sentinel-not-a-key" not in result.output
