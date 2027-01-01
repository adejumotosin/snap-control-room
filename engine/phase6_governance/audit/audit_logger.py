"""Append-only, hash-chained audit log.

Each event stores ``prev_hash`` (the previous event's ``event_hash``, or the
genesis value for the first event) and ``event_hash`` (SHA-256 of the event's
canonical JSON without ``event_hash``). Editing, deleting or reordering any
earlier line breaks the chain, and ``verify_audit_log`` reports where.

This makes tampering detectable, not impossible: someone who can rewrite the
whole file can rebuild the chain. Production deployments should also anchor
the latest hash somewhere the operator cannot edit (see audit_schema.yaml).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tools.utils import file_sha256, stable_id

GENESIS_HASH = "0" * 64
CHAIN_VERSION = 1


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def compute_event_hash(event: dict[str, Any]) -> str:
    material = {key: value for key, value in event.items() if key != "event_hash"}
    return hashlib.sha256(_canonical(material)).hexdigest()


def _display_path(path: Path, base: Path | None) -> str:
    if base is not None:
        try:
            return path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            pass
    return path.as_posix()


def create_audit_event(
    event_type: str,
    inputs: list[str | Path],
    outputs: list[str | Path],
    *,
    owner: str = "unassigned",
    approval_status: str = "not_requested",
    metadata: dict[str, Any] | None = None,
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).isoformat()
    base = Path(base_dir) if base_dir is not None else None

    def describe(path: str | Path) -> dict[str, Any]:
        value = Path(path)
        return {
            "path": _display_path(value, base),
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
        "runtime": {"python": platform.python_version(), "platform": platform.system()},
        "metadata": metadata or {},
    }


def _last_event_hash(path: Path) -> str:
    if not path.is_file():
        return GENESIS_HASH
    last_line = ""
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                last_line = line
    if not last_line:
        return GENESIS_HASH
    previous = json.loads(last_line)
    if "event_hash" not in previous:
        raise ValueError(
            f"{path} contains unchained events; archive it and start a new log before appending"
        )
    return str(previous["event_hash"])


def append_audit_event(event: dict[str, Any], path: str | Path) -> dict[str, Any]:
    """Chain ``event`` to the log's last entry, append it, and return the stored event."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    chained = {key: value for key, value in event.items() if key not in {"prev_hash", "event_hash"}}
    chained["chain_version"] = CHAIN_VERSION
    chained["prev_hash"] = _last_event_hash(target)
    chained["event_hash"] = compute_event_hash(chained)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(chained, sort_keys=True, ensure_ascii=False) + "\n")
    return chained


def verify_audit_log(path: str | Path) -> dict[str, Any]:
    """Check every event's hash and link. Returns a report; never raises on tampering."""
    target = Path(path)
    if not target.is_file():
        return {"valid": False, "events": 0, "errors": [{"line": 0, "error": "log not found"}]}
    errors: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    count = 0
    with target.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            count += 1
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append({"line": line_number, "error": f"invalid JSON: {exc.msg}"})
                break
            if event.get("prev_hash") != expected_prev:
                errors.append({"line": line_number, "error": "prev_hash does not match previous event"})
            actual = compute_event_hash(event)
            if event.get("event_hash") != actual:
                errors.append({"line": line_number, "error": "event_hash does not match contents"})
            expected_prev = str(event.get("event_hash"))
    return {
        "valid": not errors and count > 0,
        "events": count,
        "head_hash": expected_prev if count else None,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify a SNAP hash-chained audit log")
    parser.add_argument("log", nargs="?", default="outputs/governance/audit.jsonl")
    args = parser.parse_args()
    report = verify_audit_log(args.log)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)


if __name__ == "__main__":
    main()
