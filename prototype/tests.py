import unittest

from aerotrace.crypto import HashChain, Keyring
from aerotrace.defense import control_counts, traceability_rows
from aerotrace.deployment import (
    build_platform,
    issue_identities,
    make_engineer,
    make_supplier,
    operation,
    stale_operation,
)
from aerotrace.scenarios import run_rollout
from aerotrace.validation import DesignProfile

SUPPLIER = "supplier:test"
ENGINEER = "engineer:E9"
DEVICE = "device:t1"


class TestHashChain(unittest.TestCase):
    def test_verify_passes_for_untampered_chain(self):
        chain = HashChain()
        chain.append({"serial": "S-1", "cycle_count": 100})
        chain.append({"serial": "S-2", "cycle_count": 200})
        self.assertTrue(chain.verify())

    def test_verify_fails_after_tamper(self):
        chain = HashChain()
        chain.append({"serial": "S-1", "cycle_count": 100})
        chain.append({"serial": "S-2", "cycle_count": 200})
        chain.as_rows()[0]["payload"]["cycle_count"] = 999
        self.assertFalse(chain.verify())


class TestValidationOrder(unittest.TestCase):
    def test_schema_fails_before_signature(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, portal, _ = build_platform(
            DesignProfile(name="proposed", require_supplier_signature=True), keyring
        )
        malformed = operation(
            "x", "submit_certification",
            {"part_number": "P", "serial": "S"}, SUPPLIER, keyring,
        )
        result = portal.submit(malformed, make_supplier("session:x", "TEST"))
        self.assertIn("schema", result.reason)
        self.assertIn("reject schema", records.audit.events[-1])


class TestScenario1(unittest.TestCase):
    def test_current_accepts_falsified_record(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, portal, _ = build_platform(DesignProfile(), keyring)
        forged = operation(
            "y", "submit_certification",
            {"part_number": "P", "serial": "S-BAD", "certificate_ref": "C", "cycle_count": 900, "supplier": SUPPLIER},
            SUPPLIER,
        )
        self.assertTrue(portal.submit(forged, make_supplier("session:atk", "TEST")).accepted)

    def test_proposed_rejects_unsigned_submission(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, portal, _ = build_platform(
            DesignProfile(name="proposed", require_supplier_signature=True), keyring
        )
        forged = operation(
            "z", "submit_certification",
            {"part_number": "P", "serial": "S-BAD", "certificate_ref": "C", "cycle_count": 900, "supplier": SUPPLIER},
            "session:atk",
        )
        result = portal.submit(forged, make_supplier("session:atk", "TEST"))
        self.assertFalse(result.accepted)
        self.assertIn("signature", result.reason)

    def test_legitimate_signing_is_still_accepted(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, portal, _ = build_platform(
            DesignProfile(name="proposed", require_supplier_signature=True), keyring
        )
        legit = operation(
            "w", "submit_certification",
            {"part_number": "P", "serial": "S-OK", "certificate_ref": "C", "cycle_count": 100, "supplier": SUPPLIER},
            SUPPLIER, keyring,
        )
        self.assertTrue(portal.submit(legit, make_supplier(SUPPLIER, "TEST")).accepted)


class TestScenario2(unittest.TestCase):
    def test_current_accepts_forged_release(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, _, sync = build_platform(DesignProfile(), keyring)
        forged = stale_operation(
            operation(
                "q", "release_to_service",
                {"work_order": "WO-1", "engineer": ENGINEER, "station": "DEL", "customer": "A"},
                ENGINEER, sequence=1, device_id=DEVICE,
            ),
            seconds=4000,
        )
        self.assertTrue(sync.apply_batch([(forged, make_engineer(ENGINEER, "T", "DEL", "A"))])[0].accepted)

    def test_proposed_rejects_clock_manipulated_injection(self):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, DEVICE)
        records, _, sync = build_platform(
            DesignProfile(
                name="proposed",
                require_engineer_signature=True,
                server_clock_authority=True,
                monotonic_sequence=True,
            ),
            keyring,
        )
        forged = stale_operation(
            operation(
                "r", "release_to_service",
                {"work_order": "WO-1", "engineer": ENGINEER, "station": "DEL", "customer": "A"},
                ENGINEER, sequence=1, device_id=DEVICE,
            ),
            seconds=4000,
        )
        result = sync.apply_batch([(forged, make_engineer(ENGINEER, "T", "DEL", "A"))])[0]
        self.assertFalse(result.accepted)


class TestRollout(unittest.TestCase):
    def test_monitor_mode_accepts_but_logs_the_rejection(self):
        steps = {mode: (res, audit) for mode, res, audit in run_rollout()}
        res, audit = steps["monitor"]
        self.assertTrue(res.accepted)
        self.assertTrue(any("monitor only" in e for e in audit))

    def test_enforce_mode_rejects_the_same_submission(self):
        steps = {mode: (res, audit) for mode, res, audit in run_rollout()}
        res, audit = steps["enforce"]
        self.assertFalse(res.accepted)
        self.assertIn("signature", res.reason)


class TestDefense(unittest.TestCase):
    def test_every_layer_has_five_controls(self):
        self.assertEqual(control_counts(), {1: 5, 2: 5, 3: 5, 4: 5})

    def test_traceability_covers_every_stage(self):
        rows = traceability_rows()
        self.assertEqual(len(rows), 12)
        stages = {stage for _, stage, _, _, _, _ in rows}
        for expected in (
            "reconnaissance",
            "initial access",
            "credential access",
            "execution",
            "defense evasion",
            "persistence",
            "impact",
        ):
            self.assertIn(expected, stages)


if __name__ == "__main__":
    unittest.main()