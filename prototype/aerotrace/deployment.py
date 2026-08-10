from __future__ import annotations

from datetime import timedelta

from .crypto import Keyring
from .models import Actor, Operation, now_utc
from .services import RecordsService, SupplierPortal, SyncService
from .validation import DesignProfile


def build_platform(profile: DesignProfile, keyring: Keyring) -> tuple[RecordsService, SupplierPortal, SyncService]:
    records = RecordsService(keyring, profile)
    portal = SupplierPortal(records)
    sync = SyncService(records)
    return records, portal, sync


def issue_identities(keyring: Keyring, supplier: str, engineer: str, device: str) -> None:
    keyring.issue(supplier)
    keyring.issue(engineer)
    keyring.issue(device)


def make_engineer(identity: str, licence_category: str, station: str, customer: str, valid: bool = True) -> Actor:
    return Actor(
        identity=identity,
        role="engineer",
        licence_category=licence_category,
        licence_valid=valid,
        assigned_station=station,
        assigned_customer=customer,
    )


def make_supplier(identity: str, org: str) -> Actor:
    return Actor(identity=identity, role="supplier", org=org)


def operation(
    op_id: str,
    type: str,
    payload: dict,
    actor: str,
    keyring: Keyring | None = None,
    timestamp=None,
    sequence: int = 0,
    device_id: str | None = None,
) -> Operation:
    op = Operation(
        op_id=op_id,
        actor=actor,
        type=type,
        payload=payload,
        timestamp=timestamp or now_utc(),
        sequence=sequence,
        device_id=device_id,
    )
    if keyring is not None and keyring.has(actor):
        op.signature = keyring.sign(actor, payload)
    return op


def stale_operation(op: Operation, seconds: int) -> Operation:
    op.timestamp = now_utc() - timedelta(seconds=seconds)
    return op


def tamper(op: Operation, field: str, value) -> Operation:
    op.payload[field] = value
    return op
