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
    # the one place allowed to touch records. in the proposed design part
    # provenance goes into a hash chain instead of being overwritten in place.
    def __init__(self, profile):
        self.profile = profile
        self.parts = {}
        self.releases = []
        self.work_orders = {}
        self._provenance_chain = HashChain()

    def save_part(self, part_number, serial, record):
        key = "%s:%s" % (part_number, serial)
        if self.profile.hash_chained_provenance:
            self._provenance_chain.append({"part": key, **record})
            stored = self.parts.setdefault(key, {})
            stored.update(record)
            stored["chain_hash"] = self._provenance_chain.as_rows()[-1]["hash"]
        else:
            self.parts[key] = record

    def get_part(self, part_number, serial):
        return self.parts.get("%s:%s" % (part_number, serial))

    def provenance_verified(self):
        return self._provenance_chain.verify()

    def provenance_rows(self):
        return self._provenance_chain.as_rows()

    def save_release(self, work_order, record):
        self.releases.append({"work_order": work_order, **record})

    def get_release(self, work_order):
        for release in reversed(self.releases):
            if release["work_order"] == work_order:
                return release
        return None


class ProvenanceManager:
    def __init__(self, repository):
        self.repository = repository

    def apply_submission(self, op):
        p = op.payload
        self.repository.save_part(
            p["part_number"], p["serial"], {"cycle_count": p["cycle_count"], "status": "certified"}
        )

    def remaining_life(self, part_number, serial, hard_limit):
        record = self.repository.get_part(part_number, serial)
        if record is None:
            return 0
        return hard_limit - record["cycle_count"]


class CertificationManager:
    def __init__(self, repository, keyring):
        self.repository = repository
        self.keyring = keyring

    def apply_release(self, op, actor):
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
    def __init__(self, keyring, profile):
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

    def receive(self, op, actor):
        # chain order: schema first (cheap), then signature, replay, authz and
        # reconciliation. each stage assumes the previous one passed.
        failure = self._first_failure(op, actor)
        if failure is not None:
            if self.profile.monitor_only:
                # B.5 week 2: keep accepting while logging what we would have
                # rejected, so the rollout does not pause the shop floor.
                self.audit.emit("monitor only - would reject: %s" % failure)
            else:
                self.audit.emit("reject %s" % failure)
                return CertificationResult(False, failure)
        return self._accept(op, actor)

    def _first_failure(self, op, actor):
        checks = (
            ("schema", lambda: self.schema.validate(op)),
            ("signature", lambda: self.signatures.verify(op, actor)),
            ("replay", lambda: self.replay.check(op)),
            ("authorization", lambda: self.authz.authorize(op, actor)),
            ("reconciliation", lambda: self.reconciliation.check(op)),
        )
        for name, run in checks:
            problem = run()
            if problem:
                return "%s: %s" % (name, problem)
        return None

    def _accept(self, op, actor):
        if op.type == "submit_certification":
            self.provenance.apply_submission(op)
            self.audit.emit(
                "accept submission part=%s serial=%s by %s"
                % (op.payload["part_number"], op.payload["serial"], op.actor)
            )
        elif op.type == "release_to_service":
            self.certification.apply_release(op, actor)
            self.audit.emit(
                "accept release wo=%s engineer=%s by %s"
                % (op.payload["work_order"], op.payload["engineer"], op.actor)
            )
        elif op.type == "close_work_order":
            self.repository.work_orders[op.payload["work_order"]] = {"status": "closed"}
            self.audit.emit("accept close wo=%s" % op.payload["work_order"])

        return CertificationResult(True, "accepted", chain_verified=self.repository.provenance_verified())


class SupplierPortal:
    def __init__(self, records):
        self.records = records

    def submit(self, op, actor):
        return self.records.receive(op, actor)


class SyncService:
    def __init__(self, records):
        self.records = records

    def apply_batch(self, batch):
        return [self.records.receive(op, actor) for op, actor in batch]