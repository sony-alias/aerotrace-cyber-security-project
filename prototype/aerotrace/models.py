from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Actor:
    identity: str
    role: str
    licence_category: str | None = None
    licence_valid: bool = True
    assigned_station: str | None = None
    assigned_customer: str | None = None
    org: str | None = None


@dataclass
class Operation:
    op_id: str
    actor: str
    type: str
    payload: dict
    signature: str | None = None
    device_id: str | None = None
    timestamp: datetime = field(default_factory=now_utc)
    sequence: int = 0


@dataclass
class CertificationResult:
    accepted: bool
    reason: str
    chain_verified: bool | None = None


@dataclass
class AttackOutcome:
    scenario: str
    design: str
    attack_stage: str
    succeeded: bool
    detail: str
    audit_events: list[str] = field(default_factory=list)


def describe(operation: Operation) -> dict[str, Any]:
    return {
        "op_id": operation.op_id,
        "actor": operation.actor,
        "type": operation.type,
        "payload": operation.payload,
    }
