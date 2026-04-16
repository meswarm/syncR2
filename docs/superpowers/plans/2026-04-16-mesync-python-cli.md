# Mesync Python CLI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small Python CLI that reads a YAML config file and runs `rclone` backup jobs to Cloudflare R2, including manual execution, config validation, and interval-based daemon scheduling.

**Architecture:** The tool is a thin orchestration layer over `rclone`, not a reimplementation of sync behavior. Configuration loading, validation, command assembly, job execution, and scheduling live in separate focused modules so the first version stays simple while leaving room for future subcommands such as `status` or `init`.

**Tech Stack:** Python 3.11+, `typer`, `PyYAML`, standard library `subprocess`, `pathlib`, `logging`, `threading`, `time`, `dataclasses`, `pytest`

---

## File Structure

- Create: `pyproject.toml` - project metadata, dependencies, CLI entry point, pytest config
- Create: `README.md` - install, config, command usage, examples
- Create: `config.example.yaml` - example multi-job backup config
- Create: `src/mesync/__init__.py` - package marker and version export
- Create: `src/mesync/models.py` - typed dataclasses for global config, job config, and runtime state
- Create: `src/mesync/config.py` - YAML loading, `~` expansion, interval parsing, validation
- Create: `src/mesync/logging_utils.py` - console and file logger creation helpers
- Create: `src/mesync/rclone.py` - `rclone` command building and raw process execution
- Create: `src/mesync/runner.py` - `test`, `run`, `run-all` orchestration and result summarization
- Create: `src/mesync/scheduler.py` - simple per-job interval loop for `daemon`
- Create: `src/mesync/cli.py` - Typer CLI commands
- Create: `tests/test_config.py` - config parsing and validation tests
- Create: `tests/test_rclone.py` - command assembly tests
- Create: `tests/test_runner.py` - runner behavior tests with mocked subprocess calls
- Create: `tests/test_scheduler.py` - interval scheduling tests

## Assumptions

- `rclone` is already installed and available in `PATH`.
- R2 remotes and credentials are already configured in the local `rclone` config.
- The first version targets Ubuntu and local CLI use only.
- The first version will not initialize `systemd` timers automatically; interval scheduling is provided by `mesync daemon`.
- The first version will not store a persistent job history database; logs are the source of truth.

## Task 1: Initialize the project skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `src/mesync/__init__.py`
- Create: `README.md`
- Create: `config.example.yaml`

- [ ] **Step 1: Write the failing packaging smoke test**

Create `tests/test_smoke.py` with:

```python
from importlib import metadata


def test_package_metadata_exists():
    assert metadata.metadata("mesync")["Name"] == "mesync"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_smoke.py -v`
Expected: FAIL with `PackageNotFoundError` because packaging metadata does not exist yet.

- [ ] **Step 3: Create project metadata and package marker**

Create `pyproject.toml` with:

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "mesync"
version = "0.1.0"
description = "Thin rclone wrapper for config-driven directory backups to R2"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
  "PyYAML>=6.0",
  "typer>=0.12",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
]

[project.scripts]
mesync = "mesync.cli:app"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Create `src/mesync/__init__.py` with:

```python
__version__ = "0.1.0"
```

- [ ] **Step 4: Create baseline docs and example config**

Create `README.md` with:

```markdown
# Mesync

Mesync is a thin Python wrapper around `rclone` for config-driven backups to R2.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Example config

See `config.example.yaml`.

## Commands

- `mesync list --config config.yaml`
- `mesync test notes --config config.yaml`
- `mesync run notes --config config.yaml`
- `mesync run-all --config config.yaml`
- `mesync daemon --config config.yaml`
```

Create `config.example.yaml` with:

```yaml
global:
  rclone_bin: rclone
  log_dir: ~/.local/share/mesync/logs
  max_parallel: 1
  dry_run: false

jobs:
  - name: notes
    enabled: true
    local_dir: /home/txl/Code/meswarm/notes/vault
    remote: cf-r2:meswarm-notes-vault/sync
    backup_dir: cf-r2:meswarm-notes-vault/trash/{{date}}
    interval: 30m
    excludes:
      - ".obsidian/cache/**"
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python -m pip install -e ".[dev]" && pytest tests/test_smoke.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git init
git add pyproject.toml README.md config.example.yaml src/mesync/__init__.py tests/test_smoke.py
git commit -m "chore: initialize mesync project skeleton"
```

## Task 2: Implement typed config loading and validation

**Files:**
- Create: `src/mesync/models.py`
- Create: `src/mesync/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write the failing config tests**

Create `tests/test_config.py` with:

```python
from pathlib import Path

import pytest

from mesync.config import ConfigError, load_config, parse_interval_seconds


def test_parse_interval_seconds_supports_minutes_hours_and_days():
    assert parse_interval_seconds("30m") == 1800
    assert parse_interval_seconds("6h") == 21600
    assert parse_interval_seconds("2d") == 172800


def test_load_config_expands_tilde_and_builds_models(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
global:
  rclone_bin: rclone
  log_dir: ~/mesync-logs
jobs:
  - name: notes
    enabled: true
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )

    config = load_config(config_file)

    assert config.global_config.rclone_bin == "rclone"
    assert str(config.global_config.log_dir).startswith(str(Path.home()))
    assert config.jobs[0].name == "notes"
    assert config.jobs[0].interval_seconds == 1800


def test_load_config_rejects_duplicate_job_names(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/one
    remote: cf-r2:bucket/one
    interval: 30m
  - name: notes
    local_dir: /tmp/two
    remote: cf-r2:bucket/two
    interval: 30m
""".strip()
    )

    with pytest.raises(ConfigError, match="Duplicate job name"):
        load_config(config_file)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing symbol errors for `mesync.config`.

- [ ] **Step 3: Implement the config models**

Create `src/mesync/models.py` with:

```python
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class GlobalConfig:
    rclone_bin: str = "rclone"
    log_dir: Path = Path("~/.local/share/mesync/logs").expanduser()
    max_parallel: int = 1
    dry_run: bool = False


@dataclass(slots=True)
class JobConfig:
    name: str
    local_dir: Path
    remote: str
    interval: str
    enabled: bool = True
    backup_dir: str | None = None
    excludes: list[str] = field(default_factory=list)
    interval_seconds: int = 0


@dataclass(slots=True)
class AppConfig:
    global_config: GlobalConfig
    jobs: list[JobConfig]
```

- [ ] **Step 4: Implement YAML loading and validation**

Create `src/mesync/config.py` with:

```python
from __future__ import annotations

from pathlib import Path
import re

import yaml

from mesync.models import AppConfig, GlobalConfig, JobConfig


class ConfigError(ValueError):
    pass


_INTERVAL_RE = re.compile(r"^(?P<value>\d+)(?P<unit>[mhd])$")


def parse_interval_seconds(raw: str) -> int:
    match = _INTERVAL_RE.fullmatch(raw.strip())
    if not match:
        raise ConfigError(f"Invalid interval: {raw}")
    value = int(match.group("value"))
    unit = match.group("unit")
    multiplier = {"m": 60, "h": 3600, "d": 86400}[unit]
    return value * multiplier


def _expand_path(value: str) -> Path:
    return Path(value).expanduser()


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path).expanduser()
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    data = yaml.safe_load(config_path.read_text()) or {}
    global_raw = data.get("global", {})
    jobs_raw = data.get("jobs", [])

    global_config = GlobalConfig(
        rclone_bin=global_raw.get("rclone_bin", "rclone"),
        log_dir=_expand_path(global_raw.get("log_dir", "~/.local/share/mesync/logs")),
        max_parallel=int(global_raw.get("max_parallel", 1)),
        dry_run=bool(global_raw.get("dry_run", False)),
    )

    jobs: list[JobConfig] = []
    seen_names: set[str] = set()

    for item in jobs_raw:
        name = item["name"]
        if name in seen_names:
            raise ConfigError(f"Duplicate job name: {name}")
        seen_names.add(name)

        interval = item["interval"]
        job = JobConfig(
            name=name,
            enabled=bool(item.get("enabled", True)),
            local_dir=_expand_path(item["local_dir"]),
            remote=item["remote"],
            backup_dir=item.get("backup_dir"),
            interval=interval,
            excludes=list(item.get("excludes", [])),
            interval_seconds=parse_interval_seconds(interval),
        )
        jobs.append(job)

    return AppConfig(global_config=global_config, jobs=jobs)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/mesync/models.py src/mesync/config.py tests/test_config.py
git commit -m "feat: add config parsing and validation"
```

## Task 3: Build `rclone` command assembly and logging helpers

**Files:**
- Create: `src/mesync/logging_utils.py`
- Create: `src/mesync/rclone.py`
- Test: `tests/test_rclone.py`

- [ ] **Step 1: Write the failing command assembly tests**

Create `tests/test_rclone.py` with:

```python
from pathlib import Path

from mesync.models import GlobalConfig, JobConfig
from mesync.rclone import build_sync_command


def test_build_sync_command_includes_backup_dir_excludes_and_dry_run():
    global_config = GlobalConfig(rclone_bin="rclone", dry_run=True)
    job = JobConfig(
        name="notes",
        local_dir=Path("/tmp/source"),
        remote="cf-r2:bucket/sync",
        backup_dir="cf-r2:bucket/trash/{{date}}",
        excludes=[".obsidian/cache/**", "*.tmp"],
        interval="30m",
        interval_seconds=1800,
    )

    command = build_sync_command(global_config, job)

    assert command[:3] == ["rclone", "sync", "/tmp/source"]
    assert "cf-r2:bucket/sync" in command
    assert "--dry-run" in command
    assert "--exclude" in command
    assert "--backup-dir" in command
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_rclone.py -v`
Expected: FAIL because `mesync.rclone` does not exist yet.

- [ ] **Step 3: Implement logger helpers**

Create `src/mesync/logging_utils.py` with:

```python
from __future__ import annotations

import logging
from pathlib import Path


def build_job_logger(log_dir: Path, job_name: str) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"mesync.{job_name}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    file_handler = logging.FileHandler(log_dir / f"{job_name}.log")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger
```

- [ ] **Step 4: Implement `rclone` command construction and process execution**

Create `src/mesync/rclone.py` with:

```python
from __future__ import annotations

from datetime import datetime
import subprocess

from mesync.models import GlobalConfig, JobConfig


def _render_backup_dir(template: str) -> str:
    return template.replace("{{date}}", datetime.now().strftime("%Y%m%d"))


def build_sync_command(global_config: GlobalConfig, job: JobConfig) -> list[str]:
    command = [
        global_config.rclone_bin,
        "sync",
        str(job.local_dir),
        job.remote,
    ]
    if job.backup_dir:
        command.extend(["--backup-dir", _render_backup_dir(job.backup_dir)])
    for pattern in job.excludes:
        command.extend(["--exclude", pattern])
    if global_config.dry_run:
        command.append("--dry-run")
    command.append("-v")
    return command


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=False)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_rclone.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/mesync/logging_utils.py src/mesync/rclone.py tests/test_rclone.py
git commit -m "feat: add rclone command builder"
```

## Task 4: Implement runner workflows for `list`, `test`, `run`, and `run-all`

**Files:**
- Create: `src/mesync/runner.py`
- Test: `tests/test_runner.py`

- [ ] **Step 1: Write the failing runner tests**

Create `tests/test_runner.py` with:

```python
from pathlib import Path
from subprocess import CompletedProcess

from mesync.models import AppConfig, GlobalConfig, JobConfig
from mesync.runner import get_job_by_name, run_job, test_job


def make_config() -> AppConfig:
    return AppConfig(
        global_config=GlobalConfig(rclone_bin="rclone"),
        jobs=[
            JobConfig(
                name="notes",
                local_dir=Path("/tmp/source"),
                remote="cf-r2:bucket/sync",
                interval="30m",
                interval_seconds=1800,
            )
        ],
    )


def test_get_job_by_name_returns_matching_job():
    job = get_job_by_name(make_config(), "notes")
    assert job.name == "notes"


def test_test_job_rejects_missing_local_dir(tmp_path):
    config = AppConfig(
        global_config=GlobalConfig(rclone_bin="rclone"),
        jobs=[
            JobConfig(
                name="docs",
                local_dir=tmp_path / "missing",
                remote="cf-r2:bucket/docs",
                interval="30m",
                interval_seconds=1800,
            )
        ],
    )

    ok, message = test_job(config.global_config, config.jobs[0])

    assert ok is False
    assert "Local directory does not exist" in message


def test_run_job_returns_failure_summary_when_rclone_fails(monkeypatch, tmp_path):
    local_dir = tmp_path / "source"
    local_dir.mkdir()
    config = AppConfig(
        global_config=GlobalConfig(rclone_bin="rclone", log_dir=tmp_path / "logs"),
        jobs=[
            JobConfig(
                name="notes",
                local_dir=local_dir,
                remote="cf-r2:bucket/sync",
                interval="30m",
                interval_seconds=1800,
            )
        ],
    )

    def fake_run_command(command):
        return CompletedProcess(args=command, returncode=1, stdout="", stderr="AccessDenied")

    monkeypatch.setattr("mesync.runner.run_command", fake_run_command)

    result = run_job(config.global_config, config.jobs[0])

    assert result.success is False
    assert "AccessDenied" in result.summary
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_runner.py -v`
Expected: FAIL because `mesync.runner` does not exist yet.

- [ ] **Step 3: Implement runner data types and lookup**

Create `src/mesync/runner.py` with:

```python
from __future__ import annotations

from dataclasses import dataclass
from shutil import which

from mesync.logging_utils import build_job_logger
from mesync.models import AppConfig, GlobalConfig, JobConfig
from mesync.rclone import build_sync_command, run_command


@dataclass(slots=True)
class JobResult:
    job_name: str
    success: bool
    summary: str


def get_job_by_name(config: AppConfig, name: str) -> JobConfig:
    for job in config.jobs:
        if job.name == name:
            return job
    raise KeyError(f"Unknown job: {name}")


def test_job(global_config: GlobalConfig, job: JobConfig) -> tuple[bool, str]:
    if which(global_config.rclone_bin) is None:
        return False, f"rclone binary not found: {global_config.rclone_bin}"
    if not job.local_dir.exists():
        return False, f"Local directory does not exist: {job.local_dir}"
    return True, f"Job {job.name} passed local checks"
```

- [ ] **Step 4: Implement job execution and summaries**

Extend `src/mesync/runner.py` with:

```python
def run_job(global_config: GlobalConfig, job: JobConfig) -> JobResult:
    logger = build_job_logger(global_config.log_dir, job.name)
    ok, message = test_job(global_config, job)
    if not ok:
        logger.error(message)
        return JobResult(job_name=job.name, success=False, summary=message)

    command = build_sync_command(global_config, job)
    logger.info("Running command: %s", " ".join(command))
    completed = run_command(command)

    if completed.stdout:
        logger.info(completed.stdout.strip())
    if completed.stderr:
        logger.error(completed.stderr.strip())

    if completed.returncode == 0:
        return JobResult(job_name=job.name, success=True, summary=f"Job {job.name} completed successfully")

    return JobResult(
        job_name=job.name,
        success=False,
        summary=f"Job {job.name} failed: {completed.stderr.strip() or completed.stdout.strip() or 'unknown error'}",
    )


def run_all_jobs(config: AppConfig) -> list[JobResult]:
    results: list[JobResult] = []
    for job in config.jobs:
        if not job.enabled:
            continue
        results.append(run_job(config.global_config, job))
    return results
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_runner.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/mesync/runner.py tests/test_runner.py
git commit -m "feat: add backup job runner"
```

## Task 5: Implement interval-based daemon scheduling

**Files:**
- Create: `src/mesync/scheduler.py`
- Test: `tests/test_scheduler.py`

- [ ] **Step 1: Write the failing scheduler test**

Create `tests/test_scheduler.py` with:

```python
from pathlib import Path

from mesync.models import AppConfig, GlobalConfig, JobConfig
from mesync.scheduler import build_due_jobs


def test_build_due_jobs_returns_only_enabled_jobs_that_are_due():
    config = AppConfig(
        global_config=GlobalConfig(),
        jobs=[
            JobConfig(
                name="notes",
                enabled=True,
                local_dir=Path("/tmp/notes"),
                remote="cf-r2:bucket/notes",
                interval="30m",
                interval_seconds=1800,
            ),
            JobConfig(
                name="docs",
                enabled=False,
                local_dir=Path("/tmp/docs"),
                remote="cf-r2:bucket/docs",
                interval="30m",
                interval_seconds=1800,
            ),
        ],
    )
    last_run = {"notes": 0.0, "docs": 0.0}

    due_jobs = build_due_jobs(config, now=1900.0, last_run=last_run)

    assert [job.name for job in due_jobs] == ["notes"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_scheduler.py -v`
Expected: FAIL because `mesync.scheduler` does not exist yet.

- [ ] **Step 3: Implement due-job selection and daemon loop**

Create `src/mesync/scheduler.py` with:

```python
from __future__ import annotations

import time

from mesync.models import AppConfig, JobConfig
from mesync.runner import run_job


def build_due_jobs(config: AppConfig, now: float, last_run: dict[str, float]) -> list[JobConfig]:
    due_jobs: list[JobConfig] = []
    for job in config.jobs:
        if not job.enabled:
            continue
        previous = last_run.get(job.name, 0.0)
        if now - previous >= job.interval_seconds:
            due_jobs.append(job)
    return due_jobs


def run_daemon(config: AppConfig, sleep_seconds: int = 5) -> None:
    last_run: dict[str, float] = {}
    while True:
        now = time.time()
        for job in build_due_jobs(config, now=now, last_run=last_run):
            run_job(config.global_config, job)
            last_run[job.name] = time.time()
        time.sleep(sleep_seconds)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_scheduler.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/mesync/scheduler.py tests/test_scheduler.py
git commit -m "feat: add daemon scheduler"
```

## Task 6: Expose the CLI commands with Typer

**Files:**
- Create: `src/mesync/cli.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing CLI smoke tests**

Create `tests/test_cli.py` with:

```python
from typer.testing import CliRunner

from mesync.cli import app


runner = CliRunner()


def test_list_command_prints_job_names(tmp_path, monkeypatch):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )

    result = runner.invoke(app, ["list", "--config", str(config_file)])

    assert result.exit_code == 0
    assert "notes" in result.stdout
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL because `mesync.cli` does not exist yet.

- [ ] **Step 3: Implement the CLI**

Create `src/mesync/cli.py` with:

```python
from __future__ import annotations

from pathlib import Path

import typer

from mesync.config import load_config
from mesync.runner import get_job_by_name, run_all_jobs, run_job, test_job
from mesync.scheduler import run_daemon


app = typer.Typer(help="Config-driven rclone wrapper for R2 backups")


@app.command("list")
def list_jobs(config: Path = typer.Option(..., exists=True, dir_okay=False)):
    app_config = load_config(config)
    for job in app_config.jobs:
        typer.echo(f"{job.name}\tenabled={job.enabled}\tinterval={job.interval}")


@app.command("test")
def test_command(name: str, config: Path = typer.Option(..., exists=True, dir_okay=False)):
    app_config = load_config(config)
    job = get_job_by_name(app_config, name)
    ok, message = test_job(app_config.global_config, job)
    typer.echo(message)
    raise typer.Exit(code=0 if ok else 1)


@app.command("run")
def run_command_cli(name: str, config: Path = typer.Option(..., exists=True, dir_okay=False)):
    app_config = load_config(config)
    job = get_job_by_name(app_config, name)
    result = run_job(app_config.global_config, job)
    typer.echo(result.summary)
    raise typer.Exit(code=0 if result.success else 1)


@app.command("run-all")
def run_all_command(config: Path = typer.Option(..., exists=True, dir_okay=False)):
    app_config = load_config(config)
    results = run_all_jobs(app_config)
    failed = False
    for result in results:
        typer.echo(result.summary)
        failed = failed or not result.success
    raise typer.Exit(code=1 if failed else 0)


@app.command("daemon")
def daemon_command(config: Path = typer.Option(..., exists=True, dir_okay=False)):
    app_config = load_config(config)
    run_daemon(app_config)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`
Expected: PASS

- [ ] **Step 5: Update README command examples**

Ensure `README.md` includes:

```markdown
## Usage

```bash
mesync list --config config.example.yaml
mesync test notes --config config.example.yaml
mesync run notes --config config.example.yaml
mesync run-all --config config.example.yaml
mesync daemon --config config.example.yaml
```
```

- [ ] **Step 6: Commit**

```bash
git add src/mesync/cli.py README.md tests/test_cli.py
git commit -m "feat: add mesync command line interface"
```

## Task 7: Verify the full happy path locally

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Create a real local test config**

Create `config.local.yaml` with:

```yaml
global:
  rclone_bin: rclone
  log_dir: ~/.local/share/mesync/logs
  dry_run: true

jobs:
  - name: notes
    enabled: true
    local_dir: /home/txl/Code/meswarm/notes/vault
    remote: cf-r2:meswarm-notes-vault/sync
    backup_dir: cf-r2:meswarm-notes-vault/trash/{{date}}
    interval: 30m
```

- [ ] **Step 2: Verify config loads and the CLI lists jobs**

Run: `mesync list --config config.local.yaml`
Expected:

```text
notes    enabled=True    interval=30m
```

- [ ] **Step 3: Verify the job preflight check**

Run: `mesync test notes --config config.local.yaml`
Expected: exit code `0` and output containing `passed local checks`

- [ ] **Step 4: Verify the dry-run sync command**

Run: `mesync run notes --config config.local.yaml`
Expected: exit code `0` and output containing `completed successfully` or detailed `rclone` dry-run output in the job log.

- [ ] **Step 5: Run the full automated test suite**

Run: `pytest -v`
Expected: PASS for `tests/test_smoke.py`, `tests/test_config.py`, `tests/test_rclone.py`, `tests/test_runner.py`, `tests/test_scheduler.py`, and `tests/test_cli.py`

- [ ] **Step 6: Update README with troubleshooting guidance**

Add this section to `README.md`:

```markdown
## Troubleshooting

- `AccessDenied`: verify the target R2 bucket, prefix, and write permissions in your `rclone` remote.
- `Local directory does not exist`: fix `local_dir` in the YAML config.
- `rclone binary not found`: install `rclone` or set `global.rclone_bin` to the correct path.
```

- [ ] **Step 7: Commit**

```bash
git add README.md
git commit -m "docs: add verification and troubleshooting notes"
```

## Self-Review

- Spec coverage: the plan covers config-driven jobs, manual commands, interval daemon mode, logging, validation, and R2-through-rclone execution.
- Placeholder scan: no `TODO`, `TBD`, or unresolved references remain in tasks.
- Type consistency: `AppConfig`, `GlobalConfig`, `JobConfig`, `JobResult`, `load_config`, `build_sync_command`, `run_job`, and `run_daemon` are defined before later tasks use them.
