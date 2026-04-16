from pathlib import Path

from mesync.models import AppConfig, GlobalConfig, JobConfig
from mesync.scheduler import build_due_jobs, run_daemon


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


def test_run_daemon_continues_after_run_job_raises(monkeypatch):
    dummy_job = JobConfig(
        name="dummy",
        enabled=True,
        local_dir=Path("/tmp/dummy"),
        remote="cf-r2:bucket/dummy",
        interval="1m",
        interval_seconds=60,
    )
    config = AppConfig(global_config=GlobalConfig(), jobs=[])

    monkeypatch.setattr(
        "mesync.scheduler.build_due_jobs",
        lambda _config, now, last_run: [dummy_job],
    )

    calls = {"n": 0}

    def fake_run_job(global_cfg, job):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")

    monkeypatch.setattr("mesync.scheduler.run_job", fake_run_job)
    monkeypatch.setattr("mesync.scheduler.time.sleep", lambda _seconds: None)

    run_daemon(config, sleep_seconds=0, max_iterations=2)

    assert calls["n"] >= 2
