from __future__ import annotations

from pathlib import Path

import typer

from mesync.config import ConfigError, load_config
from mesync.models import AppConfig, JobConfig
from mesync.runner import get_job_by_name, run_all_jobs, run_job, test_job
from mesync.scheduler import run_daemon

app = typer.Typer(help="Config-driven rclone wrapper for R2 backups")

_DEFAULT_CONFIG = Path("config.yaml")


def _resolve_config_path(config: Path | None) -> Path:
    if config is not None:
        return config

    candidate = Path.cwd() / _DEFAULT_CONFIG
    if candidate.exists():
        return candidate

    raise typer.BadParameter(
        "Missing config file. Pass --config PATH, or create ./config.yaml in the current directory.",
        param_hint="--config",
    )


def _load_app_config(config: Path) -> AppConfig:
    try:
        return load_config(config)
    except ConfigError as e:
        raise typer.BadParameter(str(e), param_hint="config file") from e


def _get_job_or_exit(app_config: AppConfig, name: str) -> JobConfig:
    try:
        return get_job_by_name(app_config, name)
    except KeyError:
        known = ", ".join(sorted(j.name for j in app_config.jobs)) or "(none)"
        typer.echo(f"Unknown job: {name}. Known jobs: {known}", err=True)
        raise typer.Exit(1) from None


@app.command("list")
def list_jobs(
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        dir_okay=False,
        help="Path to YAML config. Defaults to ./config.yaml when omitted.",
    ),
):
    app_config = _load_app_config(_resolve_config_path(config))
    for job in app_config.jobs:
        typer.echo(f"{job.name}\tenabled={job.enabled}\tinterval={job.interval}")


@app.command("test")
def test_command(
    name: str,
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        dir_okay=False,
        help="Path to YAML config. Defaults to ./config.yaml when omitted.",
    ),
):
    app_config = _load_app_config(_resolve_config_path(config))
    job = _get_job_or_exit(app_config, name)
    ok, message = test_job(app_config.global_config, job)
    typer.echo(message)
    raise typer.Exit(code=0 if ok else 1)


@app.command("run")
def run_command_cli(
    name: str,
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        dir_okay=False,
        help="Path to YAML config. Defaults to ./config.yaml when omitted.",
    ),
):
    app_config = _load_app_config(_resolve_config_path(config))
    job = _get_job_or_exit(app_config, name)
    result = run_job(app_config.global_config, job)
    typer.echo(result.summary)
    raise typer.Exit(code=0 if result.success else 1)


@app.command("run-all")
def run_all_command(
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        dir_okay=False,
        help="Path to YAML config. Defaults to ./config.yaml when omitted.",
    ),
):
    app_config = _load_app_config(_resolve_config_path(config))
    results = run_all_jobs(app_config)
    failed = False
    for result in results:
        typer.echo(result.summary)
        failed = failed or not result.success
    raise typer.Exit(code=1 if failed else 0)


@app.command("daemon")
def daemon_command(
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        dir_okay=False,
        help="Path to YAML config. Defaults to ./config.yaml when omitted.",
    ),
):
    app_config = _load_app_config(_resolve_config_path(config))
    run_daemon(app_config)
