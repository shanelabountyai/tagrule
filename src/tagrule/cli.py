"""Command-line entry point (PRD section 10)."""

from pathlib import Path

import typer

from tagrule import __version__
from tagrule.checks import CODE_NAMES, Untagged, check_url
from tagrule.rules import DEFAULT_RULES_PATH, RulesError, load_rules, rules_hash

app = typer.Typer(add_completion=False, no_args_is_help=True, help="UTM and campaign-taxonomy governor.")

RulesOption = typer.Option(DEFAULT_RULES_PATH, "--rules", help="Path to the taxonomy YAML.")


@app.callback()
def main() -> None:
    """tagrule: naming rules as data, a link builder and an export audit."""


@app.command()
def version() -> None:
    """Print the tagrule version."""
    typer.echo(__version__)


@app.command("rules-hash")
def rules_hash_command(rules: Path = RulesOption) -> None:
    """Print the SHA-256 of the canonical rules."""
    try:
        typer.echo(rules_hash(load_rules(rules)))
    except RulesError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from None


@app.command("check-url")
def check_url_command(url: str, rules: Path = RulesOption) -> None:
    """Check one URL against the rules. Exit 0 clean or untagged, 1 findings, 2 bad rules."""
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
        line = f"{f.slot}: {codes} | raw={f.raw!r} -> {proposed} [{p.method} {p.confidence}]"
        if f.detail:
            line += f" detail={', '.join(f.detail)}"
        typer.echo(line)
    typer.echo("confidence is a fixed tier by method, not measured precision")
    raise typer.Exit(1)
