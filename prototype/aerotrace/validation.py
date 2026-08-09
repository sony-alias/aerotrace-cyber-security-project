from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .crypto import Keyring
from .models import Actor, Operation, now_utc

MAX_CLOCK_SKEW_SECONDS = 300


@dataclass
class DesignProfile:
    name: str = "current"
    require_supplier_signature: bool = False
    require_engineer_signature: bool = False
    require_device_signature: bool = False
    reconcile_certificate_references: bool = False
    server_clock_authority: bool = False
    monotonic_sequence: bool = False
    abac: bool = False
    hash_chained_provenance: bool = False
    quarantine_unverified: bool = False


class SchemaValidator:
    def validate(self, op: Operation) -> str | None:
        payload = op.payload
        if op.type == "submit_certification":
            for field in ("part_number", "serial", "certificate_ref", "cycle_count", "supplier"):
                if not payload.get(field):
                    return f"missing field '{field}'"
            if not isinstance(payload.get("cycle_count"), int) or payload["cycle_count"] < 0:
                return "invalid cycle_count"
            return None
        if op.type == "release_to_service":
            for field in ("work_order", "engineer", "station"):
                if not payload.get(field):
                    return f"missing field '{field}'"
            return None
        if op.type in ("record_task", "close_work_order"):
            return None
        return f"unknown operation type '{op.type}'"


class SignatureVerifier:
    def __init__(self, keyring: Keyring, profile: DesignProfile) -> None:
        self.keyring = keyring
        self.profile = profile

    def verify(self, op: Operation, actor: Actor) -> str | None:
        required = None
        if op.type == "submit_certification":
            required = self.profile.require_supplier_signature
        elif op.type == "release_to_service":
            required = self.profile.require_engineer_signature
        elif op.type in ("record_task", "close_work_order"):
            required = self.profile.require_device_signature

        if not required:
            return None

        if op.signature is None:
            return f"signature required for {op.type} by {actor.identity}"

        signer = self._signer_for(op, actor)
        if signer is None:
            return "no identity bound to this operation"

        if signer != actor.identity:
            return f"signature presented by {op.actor} but payload identity is {signer}"

        if not self.keyring.verify(signer, op.payload, op.signature):
            return f"signature verification failed for {signer}"

        return None

    def _signer_for(self, op: Operation, actor: Actor) -> str | None:
        if op.type == "submit_certification":
            supplier = op.payload.get("supplier")
            return supplier if supplier else actor.identity
        if op.type == "release_to_service":
            return op.payload.get("engineer")
        return op.device_id


class ReplayGuard:
    def __init__(self, profile: DesignProfile) -> None:
        self.profile = profile
        self.last_sequence: dict[str, int] = {}
        self.seen: set[str] = set()

    def check(self, op: Operation) -> str | None:
        if op.op_id in self.seen:
            return f"duplicate operation {op.op_id}"
        self.seen.add(op.op_id)

        if self.profile.monotonic_sequence:
            source = op.device_id or op.actor
            prev = self.last_sequence.get(source, 0)
            if op.sequence <= prev:
                return f"non-monotonic sequence for {source} (got {op.sequence}, expected > {prev})"
            self.last_sequence[source] = op.sequence

        if self.profile.server_clock_authority:
            skew = abs((now_utc() - op.timestamp).total_seconds())
            if skew > MAX_CLOCK_SKEW_SECONDS:
                return f"operation timestamp outside skew window ({int(skew)}s)"
        return None


class AuthzEngine:
    def __init__(self, profile: DesignProfile) -> None:
        self.profile = profile

    def authorize(self, op: Operation, actor: Actor) -> str | None:
        if op.type == "submit_certification":
            if actor.role != "supplier":
                return "only suppliers may submit certification records"
        elif op.type == "release_to_service":
            if actor.role != "engineer":
                return "only licensed engineers may release to service"
        elif op.type in ("record_task", "close_work_order"):
            if actor.role not in ("technician", "engineer"):
                return "only technicians or engineers may record tasks"

        if not self.profile.abac:
            return None

        if op.type == "release_to_service":
            eng = op.payload.get("engineer")
            if actor.identity != eng:
                return f"operation claims engineer '{eng}' but session is {actor.identity}"
            if not actor.licence_valid:
                return "licence is not currently valid"
            if actor.licence_category != op.payload.get("licence_category"):
                return "licence category does not cover this aircraft type"
            if actor.assigned_station != op.payload.get("station"):
                return "engineer not assigned to this station"
            if actor.assigned_customer != op.payload.get("customer"):
                return "engineer not assigned to this customer"

        return None


class ReconciliationCheck:
    def __init__(self, profile: DesignProfile) -> None:
        self.profile = profile
        self.known_certificates: dict[str, str] = {}
        self.known_serials: set[str] = set()

    def register_truth(self, certificate_ref: str, part_number: str) -> None:
        self.known_certificates[certificate_ref] = part_number

    def register_serial(self, serial: str) -> None:
        self.known_serials.add(serial)

    def check(self, op: Operation) -> str | None:
        if op.type != "submit_certification":
            return None
        if not self.profile.reconcile_certificate_references:
            return None

        payload = op.payload
        certificate_ref = payload["certificate_ref"]
        part_number = payload["part_number"]
        serial = payload["serial"]

        if certificate_ref not in self.known_certificates:
            if self.profile.quarantine_unverified:
                return f"certificate ref {certificate_ref} unknown to issuing source; quarantined"
            return None

        if self.known_certificates[certificate_ref] != part_number:
            return f"certificate ref {certificate_ref} belongs to a different part number"

        if serial in self.known_serials:
            return f"serial {serial} already recorded against another physical component"

        return None
