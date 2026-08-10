from __future__ import annotations

from .audit import AuditEmitter
from .crypto import HashChain, Keyring
from .models import Actor, CertificationResult, Operation, now_utc
from .validation import (
    AuthzEngine,
    DesignProfile,
    ReconciliationCheck,
    ReplayGuard,
    SchemaValidator,
    SignatureVerifier,
)


class RecordsRepository:
    def __init__(self, profile: DesignProfile) -> None:
        self.profile = profile
        self.parts: dict[str, dict] = {}
        self.releases: list[dict] = []
        self.work_orders: dict[str, dict] = {}
        self._provenance_chain = HashChain()

    def save_part(self, part_number: str, serial: str, record: dict) -> None:
        key = f"{part_number}:{serial}"
        if self.profile.hash_chained_provenance:
            self._provenance_chain.append({"part": key, **record})
            stored = self.parts.setdefault(key, {})
            stored.update(record)
            stored["chain_hash"] = self._provenance_chain.as_rows()[-1]["hash"]
        else:
            self.parts[key] = record

    def get_part(self, part_number: str, serial: str) -> dict | None:
        return self.parts.get(f"{part_number}:{serial}")

    def provenance_verified(self) -> bool:
        return self._provenance_chain.verify()

    def provenance_rows(self) -> list[dict]:
        return self._provenance_chain.as_rows()

    def save_release(self, work_order: str, record: dict) -> None:
        self.releases.append({"work_order": work_order, **record})

    def get_release(self, work_order: str) -> dict | None:
        for release in reversed(self.releases):
            if release["work_order"] == work_order:
                return release
        return None


class ProvenanceManager:
    def __init__(self, repository: RecordsRepository) -> None:
        self.repository = repository

    def apply_submission(self, op: Operation) -> None:
        p = op.payload
        self.repository.save_part(
            p["part_number"], p["serial"], {"cycle_count": p["cycle_count"], "status": "certified"}
        )

    def remaining_life(self, part_number: str, serial: str, hard_limit: int) -> int:
        record = self.repository.get_part(part_number, serial)
        if record is None:
            return 0
        return hard_limit - record["cycle_count"]


class CertificationManager:
    def __init__(self, repository: RecordsRepository, keyring: Keyring) -> None:
        self.repository = repository
        self.keyring = keyring

    def apply_release(self, op: Operation, actor: Actor) -> dict:
        p = op.payload
        if self.repository.profile.require_engineer_signature:
            record = {
                "work_order": p["work_order"],
                "engineer": p["engineer"],
                "station": p["station"],
                "signature": op.signature,
                "status": "released",
            }
        else:
            record = {"work_order": p["work_order"], "engineer": p["engineer"], "status": "released"}
        self.repository.save_release(p["work_order"], record)
        return record


class RecordsService:
    def __init__(self, keyring: Keyring, profile: DesignProfile) -> None:
        self.profile = profile
        self.keyring = keyring
        self.repository = RecordsRepository(profile)
        self.audit = AuditEmitter()
        self.schema = SchemaValidator()
        self.signatures = SignatureVerifier(keyring, profile)
        self.replay = ReplayGuard(profile)
        self.authz = AuthzEngine(profile)
        self.reconciliation = ReconciliationCheck(profile)
        self.provenance = ProvenanceManager(self.repository)
        self.certification = CertificationManager(self.repository, keyring)

    def receive(self, op: Operation, actor: Actor) -> CertificationResult:
        stage = self.schema.validate(op)
        if stage:
            self.audit.emit(f"reject schema: {stage}")
            return CertificationResult(False, f"schema: {stage}")

        stage = self.signatures.verify(op, actor)
        if stage:
            self.audit.emit(f"reject signature: {stage}")
            return CertificationResult(False, f"signature: {stage}")

        stage = self.replay.check(op)
        if stage:
            self.audit.emit(f"reject replay: {stage}")
            return CertificationResult(False, f"replay: {stage}")

        stage = self.authz.authorize(op, actor)
        if stage:
            self.audit.emit(f"reject authorization: {stage}")
            return CertificationResult(False, f"authorization: {stage}")

        stage = self.reconciliation.check(op)
        if stage:
            self.audit.emit(f"reject reconciliation: {stage}")
            return CertificationResult(False, f"reconciliation: {stage}")

        if op.type == "submit_certification":
            self.provenance.apply_submission(op)
            self.audit.emit(
                f"accept submission part={op.payload['part_number']} serial={op.payload['serial']} by {op.actor}"
            )
        elif op.type == "release_to_service":
            self.certification.apply_release(op, actor)
            self.audit.emit(
                f"accept release wo={op.payload['work_order']} engineer={op.payload['engineer']} by {op.actor}"
            )
        elif op.type == "close_work_order":
            self.repository.work_orders[op.payload["work_order"]] = {"status": "closed"}
            self.audit.emit(f"accept close wo={op.payload['work_order']}")

        return CertificationResult(True, "accepted", chain_verified=self.repository.provenance_verified())


class SupplierPortal:
    def __init__(self, records: RecordsService) -> None:
        self.records = records

    def submit(self, op: Operation, actor: Actor) -> CertificationResult:
        return self.records.receive(op, actor)


class SyncService:
    def __init__(self, records: RecordsService) -> None:
        self.records = records

    def apply_batch(self, batch: list[tuple[Operation, Actor]]) -> list[CertificationResult]:
        return [self.records.receive(op, actor) for op, actor in batch]
