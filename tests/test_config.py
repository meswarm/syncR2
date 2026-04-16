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
