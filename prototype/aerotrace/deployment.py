from datetime import timedelta

from .crypto import Keyring
from .models import Actor, Operation, now_utc
from .services import RecordsService, SupplierPortal, SyncService
from .validation import DesignProfile


def build_platform(profile, keyring):
    records = RecordsService(keyring, profile)
    portal = SupplierPortal(records)
    sync = SyncService(records)
    return records, portal, sync


def issue_identities(keyring, supplier, engineer, device):
    keyring.issue(supplier)
    keyring.issue(engineer)
    keyring.issue(device)


def make_engineer(identity, licence_category, station, customer, valid=True):
    return Actor(
        identity=identity,
        role="engineer",
        licence_category=licence_category,
        licence_valid=valid,
        assigned_station=station,
        assigned_customer=customer,
    )


def make_supplier(identity, org):
    return Actor(identity=identity, role="supplier", org=org)


def operation(op_id, type, payload, actor, keyring=None, timestamp=None, sequence=0, device_id=None):
    # builds an operation and signs it on the spot if the caller holds a key
    # for that identity, which is how the test harness produces a genuine one.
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


def stale_operation(op, seconds):
    op.timestamp = now_utc() - timedelta(seconds=seconds)
    return op


def tamper(op, field, value):
    op.payload[field] = value
    return op