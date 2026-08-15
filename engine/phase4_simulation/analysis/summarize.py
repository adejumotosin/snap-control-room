from __future__ import annotations

from collections import defaultdict
from typing import Any


def _metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    count = len(records)
    if not count:
        return {"count": 0, "adoption_rate": 0.0, "informed_rate": 0.0, "mean_trust": 0.0, "mean_exposures": 0.0, "mean_fatigue": 0.0}
    return {
        "count": count,
        "adoption_rate": round(sum(bool(row.get("adopted")) for row in records) / count, 6),
        "informed_rate": round(sum(bool(row.get("informed")) for row in records) / count, 6),
        "mean_trust": round(sum(float(row.get("trust", 0)) for row in records) / count, 6),
        "mean_exposures": round(sum(float(row.get("exposures", 0)) for row in records) / count, 6),
        "mean_fatigue": round(sum(float(row.get("fatigue", 0)) for row in records) / count, 6),
    }


def summarize_agents(
    records: list[dict[str, Any]],
    *,
    group_fields: tuple[str, ...] = ("location", "income_group", "employment"),
    minimum_group_size: int = 10,
) -> dict[str, Any]:
    groups: dict[str, dict[str, dict[str, Any]]] = {}
    eligible_rates: list[float] = []
    for field in group_fields:
        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in records:
            buckets[str(row.get(field, "unknown"))].append(row)
        groups[field] = {}
        for value, bucket in sorted(buckets.items()):
            if len(bucket) < minimum_group_size:
                groups[field][value] = {"count": len(bucket), "suppressed": True}
                continue
            metrics = _metrics(bucket)
            groups[field][value] = metrics
            eligible_rates.append(metrics["adoption_rate"])
    maximum_gap = max(eligible_rates) - min(eligible_rates) if eligible_rates else 0.0
    return {
        "overall": _metrics(records),
        "groups": groups,
        "maximum_group_outcome_gap": round(maximum_gap, 6),
        "minimum_group_size": minimum_group_size,
    }

