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
