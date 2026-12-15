"""Command-line entry point (PRD section 10)."""

from pathlib import Path

import typer

from tagrule import __version__
from tagrule.audit import audit, fixes_csv, load_export, summary_lines
from tagrule.build import build_link, load_briefs, write_links
from tagrule.checks import CODE_NAMES, Untagged, check_url
from tagrule.csvio import InputError, same_file, write_bytes_atomic
from tagrule.evaluate import load_answer_key, recall
from tagrule.golden import ManifestError, run_golden
from tagrule.rules import DEFAULT_RULES_PATH, RulesError, load_rules, rules_hash

app = typer.Typer(add_completion=False, no_args_is_help=True, help="UTM and campaign-taxonomy governor.")

RulesOption = typer.Option(DEFAULT_RULES_PATH, "--rules", help="Path to the taxonomy YAML.")
LinksOutOption = typer.Option(..., "--out", help="Where to write links.csv.")
AuditOutOption = typer.Option(..., "--out", help="Directory for fixes.csv (created if missing).")
FixturesOption = typer.Option(Path("fixtures"), "--fixtures", help="Fixtures directory (golden/ and CSVs).")
FixOption = typer.Option(False, "--fix", help="Apply NORMALISE and ALIAS proposals (confidence >= 95) only.")


def _fail(message: object) -> typer.Exit:
    typer.echo(f"error: {message}", err=True)
    return typer.Exit(2)


def _refuse_input_as_output(out: Path, *inputs: Path) -> None:
    """An output that names an input file (any spelling, symlink or hard link) is refused (D-072)."""
    for path in inputs:
        if same_file(out, path):
            raise _fail(f"{out}: is an input file ({path}); choose another output path")


@app.callback()
def main() -> None:
    """tagrule: naming rules as data, a link builder and an export audit."""


@app.command()
def version() -> None:
    """Print the tagrule version."""
    typer.echo(__version__)


@app.command("rules-hash")
def rules_hash_command(rules: Path = RulesOption) -> None:
    """Print the SHA-256 of the canonical rules, so a run can be traced to the rules it used."""
    try:
        typer.echo(rules_hash(load_rules(rules)))
    except RulesError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from None


@app.command("check-url")
def check_url_command(url: str, rules: Path = RulesOption) -> None:
    """Check one URL against the rules. Exit 0 clean or untagged, 1 findings, 2 bad input.

    Each finding prints as: slot: codes | raw=VALUE -> PROPOSAL [METHOD CONFIDENCE].
    """
    if not url.strip():
        typer.echo("error: URL is empty", err=True)
        raise typer.Exit(2)
    try:
        loaded = load_rules(rules)
    except RulesError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from None
    result = check_url(url, loaded)
    if isinstance(result, Untagged):
        typer.echo("UNTAGGED: no utm parameters; no checks run")
        return
    if not result:
        typer.echo("OK: no findings")
        return
    for f in result:
        codes = ", ".join(f"{c} {CODE_NAMES[c]}" for c in f.codes)
        p = f.proposal
        proposed = p.value if p.value is not None else "(none)"
        raw = "(absent)" if f.raw is None else repr(f.raw)
        line = f"{f.slot}: {codes} | raw={raw} -> {proposed} [{p.method} {p.confidence}]"
        if f.detail:
            line += f" detail={f.detail!r}"
        typer.echo(line)
    typer.echo("[METHOD N]: N is the confidence, a fixed tier by method, not measured precision")
    raise typer.Exit(1)


@app.command("build")
def build_command(
    briefs: Path,
    out: Path = LinksOutOption,
    fix: bool = FixOption,
    rules: Path = RulesOption,
) -> None:
    """Build tagged links from a brief file (PRD 7). Exit 0 all OK, 1 any REFUSED, 2 bad input."""
    _refuse_input_as_output(out, briefs, rules)
    try:
        loaded = load_rules(rules)
        rows = load_briefs(briefs)
    except (RulesError, InputError) as exc:
        raise _fail(exc) from None
    results = [build_link(b, loaded, fix=fix) for b in rows]
    try:
        write_links(out, results)
    except OSError as exc:
        raise _fail(f"{out}: cannot write ({exc.strerror})") from None
    refused = [r for r in results if r.status == "REFUSED"]
    for r in refused:
        typer.echo(f"REFUSED {r.brief_id}: {';'.join(r.codes)}")
    typer.echo(f"{len(results)} briefs: {len(results) - len(refused)} OK, {len(refused)} REFUSED -> {out}")
    if refused:
        raise typer.Exit(1)


@app.command("audit")
def audit_command(export: Path, out: Path = AuditOutOption, rules: Path = RulesOption) -> None:
    """Audit an export (PRD 3.4): write DIR/fixes.csv and print a summary. Exit 0, or 2 on bad input."""
    _refuse_input_as_output(out / "fixes.csv", export, rules)
    try:
        loaded = load_rules(rules)
        rows = load_export(export)
    except (RulesError, InputError) as exc:
        raise _fail(exc) from None
    result = audit(rows, loaded)
    fixes = out / "fixes.csv"
    try:
        out.mkdir(parents=True, exist_ok=True)
        write_bytes_atomic(fixes, fixes_csv(result.groups))
    except OSError as exc:
        raise _fail(f"{fixes}: cannot write ({exc.strerror})") from None
    for line in summary_lines(result, str(export), rules_hash(loaded), str(fixes)):
        typer.echo(line)


@app.command("eval")
def eval_command(fixtures: Path = FixturesOption, rules: Path = RulesOption) -> None:
    """Run every golden case, then recall against the answer key (TR-11).

    Exit 0 all golden cases match, 1 any differs, 2 manifest mismatch or bad input.
    """
    try:
        loaded = load_rules(rules)
        results = run_golden(fixtures / "golden", loaded)
        key = load_answer_key(fixtures / "answer_key.csv")
        lines = recall(
            key, load_export(fixtures / "export.csv"), load_briefs(fixtures / "briefs.csv"), loaded
        )
    except (RulesError, InputError, ManifestError) as exc:
        raise _fail(exc) from None
    typer.echo(f"golden: {fixtures / 'golden'} (hashes match MANIFEST.json)")
    for r in results:
        typer.echo(f"{r.case_id} match" if r.ok else f"{r.case_id} DIFFERS: {r.detail}")
    differ = sum(not r.ok for r in results)
    typer.echo(f"{len(results)} cases / {len(results) - differ} match / {differ} differ")
    typer.echo("")
    typer.echo(
        f"recall against {fixtures / 'answer_key.csv'}: synthetic export, defect counts are chosen inputs"
        " (D-019); a measurement, not a claim"
    )
    for line in lines:
        typer.echo(line.text())
    if differ:
        raise typer.Exit(1)
