"""Validation rule result type and status aggregation shared by the pipeline.

Kept in a tiny module of its own so naming, validators and feedback can all
use :class:`RuleResult` without circular imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

STATUSES = ("passed", "warning", "failed", "blocked", "skipped")
OWNERS = ("blender", "unreal", "environment")

_SEVERITY = {
    "failed": "error",
    "blocked": "blocked",
    "warning": "warning",
    "passed": "info",
    "skipped": "info",
}


@dataclass
class RuleResult:
    """One validation rule outcome.

    ``stage`` is one of ``geometry``, ``uv``, ``materials``, ``textures``,
    ``naming``, ``export``, ``import`` or ``asset``. ``owner`` names the side
    responsible for fixing a non-passing result: ``blender``, ``unreal`` or
    ``environment``.
    """

    rule: str
    stage: str
    status: str
    message: str
    details: dict = field(default_factory=dict)
    owner: str = "blender"
    remediation: str | None = None
    suggested_tools: list[str] = field(default_factory=list)
    severity: str | None = None

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"Invalid rule status: {self.status!r}")
        if self.owner not in OWNERS:
            raise ValueError(f"Invalid rule owner: {self.owner!r}")
        if self.severity is None:
            self.severity = _SEVERITY[self.status]

    @property
    def failing(self) -> bool:
        return self.status in ("failed", "blocked")

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "stage": self.stage,
            "status": self.status,
            "severity": self.severity,
            "message": self.message,
            "details": self.details,
            "owner": self.owner,
            "remediation": self.remediation,
            "suggested_tools": list(self.suggested_tools),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RuleResult":
        return cls(
            rule=str(data.get("rule", "")),
            stage=str(data.get("stage", "asset")),
            status=str(data.get("status", "failed")),
            message=str(data.get("message", "")),
            details=dict(data.get("details") or {}),
            owner=str(data.get("owner", "blender")),
            remediation=data.get("remediation"),
            suggested_tools=list(data.get("suggested_tools") or []),
            severity=data.get("severity"),
        )


def status_of(item: RuleResult | dict) -> str:
    if isinstance(item, RuleResult):
        return item.status
    return str(item.get("status", "failed"))


def aggregate_status(results: Iterable[RuleResult | dict]) -> str:
    """Aggregate rule results into a stage status.

    Precedence: ``failed`` > ``blocked`` > ``warning`` > ``passed`` >
    ``skipped``. An empty collection is ``skipped``.
    """
    statuses = {status_of(r) for r in results}
    if not statuses:
        return "skipped"
    for candidate in ("failed", "blocked", "warning", "passed"):
        if candidate in statuses:
            return candidate
    return "skipped"


def overall_status(stage_statuses: Iterable[str]) -> str:
    """Aggregate stage statuses, ignoring stages that were skipped."""
    statuses = {s for s in stage_statuses if s and s != "skipped"}
    if not statuses:
        return "skipped"
    for candidate in ("failed", "blocked", "warning", "passed"):
        if candidate in statuses:
            return candidate
    return "skipped"


def group_by_stage(results: Iterable[RuleResult]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for result in results:
        grouped.setdefault(result.stage, []).append(result.to_dict())
    return grouped
