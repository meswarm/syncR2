from pathlib import Path
from subprocess import CompletedProcess

import pytest

from mesync import runner
from mesync.models import AppConfig, GlobalConfig, JobConfig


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
    job = runner.get_job_by_name(make_config(), "notes")
    assert job.name == "notes"


def test_get_job_by_name_raises_key_error_for_unknown_job():
    with pytest.raises(KeyError, match="Unknown job: missing"):
        runner.get_job_by_name(make_config(), "missing")


def test_run_all_jobs_runs_all_enabled_jobs(monkeypatch, tmp_path):
    local_a = tmp_path / "a"
    local_b = tmp_path / "b"
    local_a.mkdir()
    local_b.mkdir()
    config = AppConfig(
        global_config=GlobalConfig(rclone_bin="rclone", log_dir=tmp_path / "logs"),
        jobs=[
            JobConfig(
                name="job_a",
                local_dir=local_a,
                remote="remote:a",
                interval="30m",
                interval_seconds=1800,
                enabled=True,
            ),
            JobConfig(
                name="job_b",
                local_dir=local_b,
                remote="remote:b",
                interval="30m",
                interval_seconds=1800,
                enabled=True,
            ),
        ],
    )

    monkeypatch.setattr("mesync.runner.which", lambda _bin: "/usr/bin/rclone")

    def fake_run_command(command):
        return CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr("mesync.runner.run_command", fake_run_command)

    results = runner.run_all_jobs(config)

    assert len(results) == 2
    assert {r.job_name for r in results} == {"job_a", "job_b"}
    assert all(r.success for r in results)


def test_run_all_jobs_skips_disabled_jobs(monkeypatch, tmp_path):
    local_a = tmp_path / "a"
    local_a.mkdir()
    local_b = tmp_path / "b"
    config = AppConfig(
        global_config=GlobalConfig(rclone_bin="rclone", log_dir=tmp_path / "logs"),
        jobs=[
            JobConfig(
                name="job_a",
                local_dir=local_a,
                remote="remote:a",
                interval="30m",
                interval_seconds=1800,
                enabled=True,
            ),
            JobConfig(
                name="job_b",
                local_dir=local_b,
                remote="remote:b",
                interval="30m",
                interval_seconds=1800,
                enabled=False,
            ),
        ],
    )

    monkeypatch.setattr("mesync.runner.which", lambda _bin: "/usr/bin/rclone")

    def fake_run_command(command):
        return CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr("mesync.runner.run_command", fake_run_command)

    results = runner.run_all_jobs(config)

    assert len(results) == 1
    assert results[0].job_name == "job_a"
    assert results[0].success is True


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

    ok, message = runner.test_job(config.global_config, config.jobs[0])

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

    monkeypatch.setattr("mesync.runner.which", lambda _bin: "/usr/bin/rclone")

    def fake_run_command(command):
        return CompletedProcess(args=command, returncode=1, stdout="", stderr="AccessDenied")

    monkeypatch.setattr("mesync.runner.run_command", fake_run_command)

    result = runner.run_job(config.global_config, config.jobs[0])

    assert result.success is False
    assert "AccessDenied" in result.summary
