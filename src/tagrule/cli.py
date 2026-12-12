"""Command-line entry point. Phase 0: version only."""

import typer

from tagrule import __version__

app = typer.Typer(add_completion=False, no_args_is_help=True, help="UTM and campaign-taxonomy governor.")


@app.callback()
def main() -> None:
    """tagrule: naming rules as data, a link builder and an export audit."""


@app.command()
def version() -> None:
    """Print the tagrule version."""
    typer.echo(__version__)
