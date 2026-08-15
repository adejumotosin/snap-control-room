from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tools.utils import file_sha256, stable_id


def create_audit_event(
    event_type: str,
    inputs: list[str | Path],
    outputs: list[str | Path],
    *,
    owner: str = "unassigned",
    approval_status: str = "not_requested",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).isoformat()

    def describe(path: str | Path) -> dict[str, Any]:
        value = Path(path)
        return {
            "path": str(value),
            "sha256": file_sha256(value) if value.is_file() else None,
            "exists": value.exists(),
        }

    return {
        "audit_id": stable_id(event_type, timestamp, owner, prefix="audit_"),
        "timestamp_utc": timestamp,
        "event_type": event_type,
        "owner": owner,
        "approval_status": approval_status,
        "inputs": [describe(path) for path in inputs],
        "outputs": [describe(path) for path in outputs],
        "runtime": {"python": platform.python_version(), "platform": platform.platform()},
        "metadata": metadata or {},
    }


def append_audit_event(event: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")

