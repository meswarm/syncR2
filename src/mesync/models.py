from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class GlobalConfig:
    rclone_bin: str = "rclone"
    log_dir: Path = Path("~/.local/share/mesync/logs").expanduser()
    max_parallel: int = 1
    dry_run: bool = False


@dataclass(slots=True)
class JobConfig:
    name: str
    local_dir: Path
    remote: str
    interval: str
    enabled: bool = True
    backup_dir: str | None = None
    excludes: list[str] = field(default_factory=list)
    interval_seconds: int = 0


@dataclass(slots=True)
class AppConfig:
    global_config: GlobalConfig
    jobs: list[JobConfig]
