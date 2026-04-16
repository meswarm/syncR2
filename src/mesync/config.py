from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Mapping

import yaml

from mesync.models import AppConfig, GlobalConfig, JobConfig
from mesync.names import validate_job_name


class ConfigError(ValueError):
    pass


_INTERVAL_RE = re.compile(r"^(?P<value>\d+)(?P<unit>[mhd])$")

_TRUE_STRINGS = frozenset(("true", "yes", "1", "on"))
_FALSE_STRINGS = frozenset(("false", "no", "0", "off"))

_REQUIRED_JOB_KEYS = ("name", "local_dir", "remote", "interval")


def parse_interval_seconds(raw: str) -> int:
    match = _INTERVAL_RE.fullmatch(raw.strip())
    if not match:
        raise ConfigError(f"Invalid interval: {raw}")
    value = int(match.group("value"))
    if value == 0:
        raise ConfigError(f"Invalid interval (zero not allowed): {raw}")
    unit = match.group("unit")
    multiplier = {"m": 60, "h": 3600, "d": 86400}[unit]
    return value * multiplier


def _expand_path(value: str) -> Path:
    return Path(value).expanduser()


def _coerce_bool(value: Any, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        key = value.strip().lower()
        if key in _TRUE_STRINGS:
            return True
        if key in _FALSE_STRINGS:
            return False
        raise ConfigError(
            f"{field} must be a boolean or one of "
            f"true/false, yes/no, 1/0, on/off (case-insensitive); got {value!r}"
        )
    raise ConfigError(
        f"{field} must be a boolean or one of "
        f"true/false, yes/no, 1/0, on/off (case-insensitive); got {type(value).__name__}"
    )


def _parse_max_parallel(value: Any, field: str = "global.max_parallel") -> int:
    if isinstance(value, bool):
        raise ConfigError(f"{field} must be an int or a string of digits; got bool")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        s = value.strip()
        if not s.isdigit():
            raise ConfigError(f"{field} must be an int or a string of digits")
        try:
            return int(s)
        except ValueError as e:
            raise ConfigError(f"{field} must be an int or a string of digits") from e
    raise ConfigError(f"{field} must be an int or a string of digits; got {type(value).__name__}")


def _require_non_empty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{field} must be a non-empty string")
    return value.strip()


def _parse_job_excludes(value: Any, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ConfigError(f"{field} must be a list of non-empty strings")
    out: list[str] = []
    for i, el in enumerate(value):
        if not isinstance(el, str):
            raise ConfigError(f"{field}[{i}] must be a non-empty string")
        s = el.strip()
        if not s:
            raise ConfigError(f"{field}[{i}] must be a non-empty string")
        out.append(s)
    return out


def _parse_optional_backup_dir(value: Any, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ConfigError(f"{field} must be a string or null")
    s = value.strip()
    if not s:
        raise ConfigError(f"{field} must be omitted or a non-empty string")
    return s


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path).expanduser()
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML: {e}") from e

    if raw is None:
        data: Mapping[str, Any] = {}
    elif isinstance(raw, dict):
        data = raw
    else:
        raise ConfigError("Config root must be a mapping")

    if "global" in data:
        global_raw = data["global"]
        if global_raw is None or not isinstance(global_raw, dict):
            raise ConfigError("global must be a mapping")
    else:
        global_raw = {}

    if "jobs" not in data:
        jobs_raw: list[Any] = []
    else:
        jobs_raw = data["jobs"]
        if jobs_raw is None or not isinstance(jobs_raw, list):
            raise ConfigError("jobs must be a list")

    if "rclone_bin" in global_raw:
        rb = global_raw["rclone_bin"]
        if not isinstance(rb, str) or not rb.strip():
            raise ConfigError("global.rclone_bin must be a non-empty string")
        rclone_bin = rb.strip()
    else:
        rclone_bin = "rclone"

    if "log_dir" in global_raw:
        ld = global_raw["log_dir"]
        if not isinstance(ld, str):
            raise ConfigError("global.log_dir must be a string")
        log_dir = _expand_path(ld)
    else:
        log_dir = _expand_path("~/.local/share/mesync/logs")

    if "max_parallel" in global_raw:
        max_parallel = _parse_max_parallel(global_raw["max_parallel"])
    else:
        max_parallel = 1

    if max_parallel != 1:
        raise ConfigError(
            "global.max_parallel must be 1 until parallel execution is implemented "
            f"(got {max_parallel})"
        )

    if "dry_run" in global_raw:
        dry_run = _coerce_bool(global_raw["dry_run"], "global.dry_run")
    else:
        dry_run = False

    global_config = GlobalConfig(
        rclone_bin=rclone_bin,
        log_dir=log_dir,
        max_parallel=max_parallel,
        dry_run=dry_run,
    )

    jobs: list[JobConfig] = []
    seen_names: set[str] = set()

    for idx, item in enumerate(jobs_raw):
        if not isinstance(item, dict):
            raise ConfigError(f"jobs[{idx}] must be a mapping")

        for key in _REQUIRED_JOB_KEYS:
            if key not in item:
                raise ConfigError(f"jobs[{idx}] missing required field {key!r}")

        name = _require_non_empty_str(item["name"], f"jobs[{idx}].name")
        try:
            validate_job_name(name)
        except ValueError as e:
            raise ConfigError(f"jobs[{idx}].name: {e}") from e
        local_dir_raw = _require_non_empty_str(item["local_dir"], f"jobs[{idx}].local_dir")
        remote = _require_non_empty_str(item["remote"], f"jobs[{idx}].remote")
        interval = _require_non_empty_str(item["interval"], f"jobs[{idx}].interval")

        if name in seen_names:
            raise ConfigError(f"Duplicate job name: {name}")
        seen_names.add(name)

        if "enabled" in item:
            enabled = _coerce_bool(item["enabled"], f"jobs[{idx}].enabled")
        else:
            enabled = True

        if "backup_dir" in item:
            backup_dir = _parse_optional_backup_dir(
                item["backup_dir"], f"jobs[{idx}].backup_dir"
            )
        else:
            backup_dir = None

        if "excludes" in item:
            excludes = _parse_job_excludes(
                item["excludes"], f"jobs[{idx}].excludes"
            )
        else:
            excludes = []

        job = JobConfig(
            name=name,
            enabled=enabled,
            local_dir=_expand_path(local_dir_raw),
            remote=remote,
            backup_dir=backup_dir,
            interval=interval,
            excludes=excludes,
            interval_seconds=parse_interval_seconds(interval),
        )
        jobs.append(job)

    return AppConfig(global_config=global_config, jobs=jobs)
