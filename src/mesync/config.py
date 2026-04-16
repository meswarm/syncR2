from __future__ import annotations

from pathlib import Path
import re

import yaml

from mesync.models import AppConfig, GlobalConfig, JobConfig


class ConfigError(ValueError):
    pass


_INTERVAL_RE = re.compile(r"^(?P<value>\d+)(?P<unit>[mhd])$")


def parse_interval_seconds(raw: str) -> int:
    match = _INTERVAL_RE.fullmatch(raw.strip())
    if not match:
        raise ConfigError(f"Invalid interval: {raw}")
    value = int(match.group("value"))
    unit = match.group("unit")
    multiplier = {"m": 60, "h": 3600, "d": 86400}[unit]
    return value * multiplier


def _expand_path(value: str) -> Path:
    return Path(value).expanduser()


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path).expanduser()
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    data = yaml.safe_load(config_path.read_text()) or {}
    global_raw = data.get("global", {})
    jobs_raw = data.get("jobs", [])

    global_config = GlobalConfig(
        rclone_bin=global_raw.get("rclone_bin", "rclone"),
        log_dir=_expand_path(global_raw.get("log_dir", "~/.local/share/mesync/logs")),
        max_parallel=int(global_raw.get("max_parallel", 1)),
        dry_run=bool(global_raw.get("dry_run", False)),
    )

    jobs: list[JobConfig] = []
    seen_names: set[str] = set()

    for item in jobs_raw:
        name = item["name"]
        if name in seen_names:
            raise ConfigError(f"Duplicate job name: {name}")
        seen_names.add(name)

        interval = item["interval"]
        job = JobConfig(
            name=name,
            enabled=bool(item.get("enabled", True)),
            local_dir=_expand_path(item["local_dir"]),
            remote=item["remote"],
            backup_dir=item.get("backup_dir"),
            interval=interval,
            excludes=list(item.get("excludes", [])),
            interval_seconds=parse_interval_seconds(interval),
        )
        jobs.append(job)

    return AppConfig(global_config=global_config, jobs=jobs)
