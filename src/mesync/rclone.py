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
