from __future__ import annotations

import logging
import os
from pathlib import Path


def _validate_job_name(job_name: str) -> None:
    if not job_name or not job_name.strip():
        raise ValueError("job_name must be non-empty and cannot be whitespace only")
    if (
        ".." in job_name
        or "/" in job_name
        or "\\" in job_name
        or os.sep in job_name
    ):
        raise ValueError(
            "job_name must not contain path separators, '..', or backslashes"
        )


def build_job_logger(log_dir: Path, job_name: str) -> logging.Logger:
    _validate_job_name(job_name)
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"mesync.{job_name}")
    logger.setLevel(logging.INFO)
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    file_handler = logging.FileHandler(log_dir / f"{job_name}.log")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger
