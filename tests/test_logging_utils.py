from __future__ import annotations

from pathlib import Path

import pytest

from mesync.logging_utils import build_job_logger


def test_build_job_logger_twice_same_name(tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    name = "myjob"
    logger1 = build_job_logger(log_dir, name)
    logger1.info("first")
    logger2 = build_job_logger(log_dir, name)
    logger2.info("second")

    assert logger2 is logger1
    assert len(logger2.handlers) == 1
    log_file = log_dir / f"{name}.log"
    assert log_file.is_file()
    text = log_file.read_text()
    assert "first" in text
    assert "second" in text


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "   ",
        "a/b",
        r"a\b",
        "a..b",
        "../x",
        "x..",
    ],
)
def test_build_job_logger_invalid_name_rejected(tmp_path: Path, bad_name: str) -> None:
    with pytest.raises(ValueError):
        build_job_logger(tmp_path / "logs", bad_name)


def test_build_job_logger_invalid_name_no_log_file(tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    with pytest.raises(ValueError):
        build_job_logger(log_dir, "bad/name")
    assert not (log_dir / "bad").exists()
