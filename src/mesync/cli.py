"""Minimal Mesync CLI (placeholder until real commands land)."""

import typer

app = typer.Typer(
    help="Mesync: thin rclone wrapper for config-driven backups to R2.",
)


@app.callback(invoke_without_command=True)
def _main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        typer.echo(
            "Mesync CLI placeholder; use mesync --help for options. "
            "Real commands will be added in a later task.",
        )
