"""Governance gate rules, shared by the demo pipeline and the scenario preview.

Checks, all of which must pass before a run can even be sent for human
approval (real deployment is never authorised by this code):

* saturation score below ``governance.maximum_saturation_score``
* maximum group outcome gap at most ``governance.maximum_group_outcome_gap``
* mean exposures per agent at most ``simulation.maximum_recommended_exposures``
* smallest reported persona cohort at least ``privacy.minimum_persona_cohort``

The exposure check exists because the saturation score caps frequency
pressure at 100%: a campaign at twice the recommended frequency scores the
same on that component as one exactly at it, so a varied enough campaign
could pass on saturation alone while still over-exposing people.
"""

from __future__ import annotations

from typing import Any


def gate_checks(
    *,
    saturation_score: float,
    group_gap: float,
    mean_exposures: float,
    smallest_cohort: int | None,
    config: dict[str, Any],
    include_cohort: bool = True,
) -> list[dict[str, Any]]:
    """``include_cohort`` is False for previews, which build no personas."""
    governance = config["governance"]
    maximum_saturation = float(governance["maximum_saturation_score"])
    maximum_gap = float(governance["maximum_group_outcome_gap"])
    maximum_exposures = float(config["simulation"]["maximum_recommended_exposures"])
    minimum_cohort = int(config["privacy"]["minimum_persona_cohort"])
    checks = [
        {
            "id": "saturation_score",
            "label": "Saturation score",
            "value": saturation_score,
            "limit": maximum_saturation,
            "rule": "below",
            "passed": saturation_score < maximum_saturation,
        },
        {
            "id": "mean_exposures",
            "label": "Mean exposures per agent",
            "value": round(mean_exposures, 2),
            "limit": maximum_exposures,
            "rule": "at_most",
            "passed": mean_exposures <= maximum_exposures,
        },
        {
            "id": "maximum_group_outcome_gap",
            "label": "Group outcome gap",
            "value": group_gap,
            "limit": maximum_gap,
            "rule": "at_most",
            "passed": group_gap <= maximum_gap,
        },
    ]
    if include_cohort:
        checks.append(
            {
                "id": "minimum_cohort",
                "label": "Smallest reported cohort",
                "value": smallest_cohort,
                "limit": minimum_cohort,
                "rule": "at_least",
                "passed": smallest_cohort is None or smallest_cohort >= minimum_cohort,
            }
        )
    return checks


def failed_check_ids(checks: list[dict[str, Any]]) -> list[str]:
    return [check["id"] for check in checks if not check["passed"]]


def recommended_action(checks: list[dict[str, Any]], saturation_action: str) -> str:
    failed = set(failed_check_ids(checks))
    if "mean_exposures" in failed:
        return "Reduce reach or the number of steps so each person sees the campaign less often."
    if "saturation_score" in failed:
        return saturation_action
    if "maximum_group_outcome_gap" in failed:
        return "Investigate why outcomes differ between groups before going further."
    if failed:
        return "Resolve the failed checks before requesting human approval."
    return "Thresholds passed. Request human approval before any real-world use."


def evaluate_governance_gate(
    *,
    saturation: dict[str, Any],
    group_gap: float,
    smallest_cohort: int | None,
    config: dict[str, Any],
) -> dict[str, Any]:
    checks = gate_checks(
        saturation_score=saturation["score"],
        group_gap=group_gap,
        mean_exposures=float(saturation["components"]["mean_exposures"]),
        smallest_cohort=smallest_cohort,
        config=config,
    )
    thresholds_passed = all(check["passed"] for check in checks)
    return {
        "checks": checks,
        "failed_checks": failed_check_ids(checks),
        "thresholds_passed": thresholds_passed,
        "maximum_group_outcome_gap": group_gap,
        "saturation_aggregation": saturation["aggregation"],
        "recommended_action": recommended_action(checks, saturation["recommended_action"]),
        "human_approval_required": bool(config["governance"]["require_human_approval"]),
        "human_approval_status": "not_requested",
        "real_deployment_authorised": False,
        "status": "pending_human_approval" if thresholds_passed else "blocked_pending_revision",
    }
