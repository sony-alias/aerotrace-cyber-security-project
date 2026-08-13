from dataclasses import dataclass
from datetime import datetime, timezone

from .crypto import Keyring
from .models import Actor, Operation, now_utc

MAX_CLOCK_SKEW_SECONDS = 300


@dataclass
class DesignProfile:
    # switches between the current design (session auth, mutable rows, no proof
    # of authorship) and the proposed one (identity-bound signing, hash-chained
    # provenance, server clock, ABAC, reconciliation).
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
    monitor_only: bool = False


class SchemaValidator:
    # structural checks only. keeps malformed traffic out of the crypto stages,
    # which is why it runs first in the chain.
    def validate(self, op):
        payload = op.payload
        if op.type == "submit_certification":
            for field in ("part_number", "serial", "certificate_ref", "cycle_count", "supplier"):
                if not payload.get(field):
                    return "missing field '%s'" % field
            if not isinstance(payload.get("cycle_count"), int) or payload["cycle_count"] < 0:
                return "invalid cycle_count"
            return None
        if op.type == "release_to_service":
            for field in ("work_order", "engineer", "station"):
                if not payload.get(field):
                    return "missing field '%s'" % field
            return None
        if op.type in ("record_task", "close_work_order"):
            return None
        return "unknown operation type '%s'" % op.type


class SignatureVerifier:
    def __init__(self, keyring, profile):
        self.keyring = keyring
        self.profile = profile

    def verify(self, op, actor):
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
            return "signature required for %s by %s" % (op.type, actor.identity)

        signer = self._signer_for(op, actor)
        if signer is None:
            return "no identity bound to this operation"

        # the signature must come from the identity the payload claims, not just
        # anyone holding a valid key. this is the check that blocks scenario 2.
        if signer != actor.identity:
            return "signature presented by %s but payload identity is %s" % (op.actor, signer)

        if not self.keyring.verify(signer, op.payload, op.signature):
            return "signature verification failed for %s" % signer

        return None

    def _signer_for(self, op, actor):
        if op.type == "submit_certification":
            supplier = op.payload.get("supplier")
            return supplier if supplier else actor.identity
        if op.type == "release_to_service":
            return op.payload.get("engineer")
        return op.device_id


class ReplayGuard:
    def __init__(self, profile):
        self.profile = profile
        self.last_sequence = {}
        self.seen = set()

    def check(self, op):
        if op.op_id in self.seen:
            return "duplicate operation %s" % op.op_id
        self.seen.add(op.op_id)

        if self.profile.monotonic_sequence:
            source = op.device_id or op.actor
            prev = self.last_sequence.get(source, 0)
            if op.sequence <= prev:
                return "non-monotonic sequence for %s (got %s, expected > %s)" % (source, op.sequence, prev)
            self.last_sequence[source] = op.sequence

        if self.profile.server_clock_authority:
            skew = abs((now_utc() - op.timestamp).total_seconds())
            if skew > MAX_CLOCK_SKEW_SECONDS:
                return "operation timestamp outside skew window (%ss)" % int(skew)
        return None


class AuthzEngine:
    def __init__(self, profile):
        self.profile = profile

    def authorize(self, op, actor):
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
                return "operation claims engineer '%s' but session is %s" % (eng, actor.identity)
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
    # knows the set of genuine certificate references and serials, so it can
    # catch a valid-looking submission that does not correspond to reality.
    def __init__(self, profile):
        self.profile = profile
        self.known_certificates = {}
        self.known_serials = set()

    def register_truth(self, certificate_ref, part_number):
        self.known_certificates[certificate_ref] = part_number

    def register_serial(self, serial):
        self.known_serials.add(serial)

    def check(self, op):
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
                return "certificate ref %s unknown to issuing source; quarantined" % certificate_ref
            return None

        if self.known_certificates[certificate_ref] != part_number:
            return "certificate ref %s belongs to a different part number" % certificate_ref

        if serial in self.known_serials:
            return "serial %s already recorded against another physical component" % serial

        return None