from __future__ import annotations

import os


def validate_job_name(name: str) -> None:
    """Reject values that are unsafe as log filenames or path components."""
    if not name or not name.strip():
        raise ValueError("job_name must be non-empty and cannot be whitespace only")
    if (
        ".." in name
        or "/" in name
        or "\\" in name
        or os.sep in name
    ):
        raise ValueError(
            "job_name must not contain path separators, '..', or backslashes"
        )
