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


def test_dry_run_false_string_parses_false(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
global:
  dry_run: "false"
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )
    assert load_config(config_file).global_config.dry_run is False


def test_enabled_false_string_parses_false(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    enabled: "false"
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )
    assert load_config(config_file).jobs[0].enabled is False


def test_invalid_jobs_type_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("jobs: not-a-list\n")
    with pytest.raises(ConfigError, match="jobs must be a list"):
        load_config(config_file)


def test_missing_required_job_field_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
""".strip()
    )
    with pytest.raises(ConfigError, match="missing required field"):
        load_config(config_file)


def test_max_parallel_one_digit_string_parses(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
global:
  max_parallel: "1"
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )
    assert load_config(config_file).global_config.max_parallel == 1


def test_max_parallel_two_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
global:
  max_parallel: 2
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )
    with pytest.raises(ConfigError, match="global.max_parallel must be 1"):
        load_config(config_file)


def test_invalid_job_name_slash_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: bad/name
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )
    with pytest.raises(ConfigError, match=r"jobs\[0\]\.name"):
        load_config(config_file)


def test_zero_interval_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 0m
""".strip()
    )
    with pytest.raises(ConfigError, match="zero not allowed"):
        load_config(config_file)


def test_excludes_null_loads_as_empty_list(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
    excludes: null
""".strip()
    )
    assert load_config(config_file).jobs[0].excludes == []


def test_excludes_non_string_element_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
    excludes: [1]
""".strip()
    )
    with pytest.raises(ConfigError, match=r"jobs\[0\]\.excludes\[0\]"):
        load_config(config_file)


def test_backup_dir_wrong_type_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
    backup_dir: 123
""".strip()
    )
    with pytest.raises(ConfigError, match="jobs\\[0\\]\\.backup_dir"):
        load_config(config_file)


def test_backup_dir_empty_string_raises_config_error(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
    backup_dir: ""
""".strip()
    )
    with pytest.raises(ConfigError, match="jobs\\[0\\]\\.backup_dir"):
        load_config(config_file)
