import hashlib
import json

from pathlib import Path
from typing import Any


def fingerprint(data: dict[str, Any]) -> str:
    """Generate a stable fingerprint for a configuration."""

    serialized = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def fingerprint_file(path: Path) -> str:
    """Generate a fingerprint for a file's contents."""

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()