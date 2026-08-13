from dataclasses import dataclass, field
from datetime import datetime, timezone


def now_utc():
    return datetime.now(timezone.utc)


@dataclass
class Actor:
    identity: str
    role: str
    licence_category: str = None
    licence_valid: bool = True
    assigned_station: str = None
    assigned_customer: str = None
    org: str = None


@dataclass
class Operation:
    op_id: str
    actor: str
    type: str
    payload: dict
    signature: str = None
    device_id: str = None
    timestamp: datetime = field(default_factory=now_utc)
    sequence: int = 0


@dataclass
class CertificationResult:
    accepted: bool
    reason: str
    chain_verified: bool = None


@dataclass
class AttackOutcome:
    scenario: str
    design: str
    attack_stage: str
    succeeded: bool
    detail: str
    audit_events: list = field(default_factory=list)