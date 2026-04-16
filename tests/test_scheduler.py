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
