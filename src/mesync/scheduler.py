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
