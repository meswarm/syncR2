from __future__ import annotations

import logging
from pathlib import Path

from mesync.names import validate_job_name


def build_job_logger(log_dir: Path, job_name: str) -> logging.Logger:
    validate_job_name(job_name)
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
