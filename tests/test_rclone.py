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
