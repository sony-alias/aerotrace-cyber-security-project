from aerotrace.crypto import Keyring
from aerotrace.deployment import (
    build_platform,
    issue_identities,
    make_engineer,
    make_supplier,
    operation,
    stale_operation,
    tamper,
)
from aerotrace.models import AttackOutcome
from aerotrace.validation import DesignProfile

SUPPLIER = "supplier:acme-aero"
ENGINEER = "engineer:E1"
EDGE_DEVICE = "device:edge-1"
PART_NUMBER = "TURBINE-1000"
GENUINE_SERIAL = "SER-0001"
SCRAP_SERIAL = "SER-9999"
CERT_REF = "EASA-145.xxxx"
HARD_LIFE_LIMIT = 1000
MAX_CLOCK_SKEW_SECONDS = 300


def _register_truth(records):
    # the issuing authority's genuine data, which the proposed design
    # reconciles submissions against.
    records.reconciliation.register_truth(CERT_REF, PART_NUMBER)
    records.reconciliation.register_serial(GENUINE_SERIAL)


def _proposed_profile(**extra):
    base = dict(
        name="proposed",
        require_supplier_signature=True,
        reconcile_certificate_references=True,
        quarantine_unverified=True,
        hash_chained_provenance=True,
    )
    base.update(extra)
    return DesignProfile(**base)


def run_scenario_1():
    """supplier provenance laundering: a supplier submits certification data for
    a scrapped serial using a genuine certificate reference. current design
    writes it silently; proposed design blocks it at execution."""
    outcomes = []

    for profile, label in (
        (DesignProfile(name="current"), "current design"),
        (_proposed_profile(), "proposed design"),
    ):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, EDGE_DEVICE)
        records, portal, _ = build_platform(profile, keyring)
        _register_truth(records)

        supplier = make_supplier("session:attacker-1", "ACME Aero")

        # reconnaissance: probe the validation schema with a malformed message
        recon = operation(
            "recon-1", "submit_certification",
            {"part_number": "?", "serial": "?", "certificate_ref": "?", "cycle_count": -5, "supplier": SUPPLIER},
            SUPPLIER,
        )
        recon_result = portal.submit(recon, supplier)

        # execution: the actual falsified submission, deliberately unsigned
        forged = operation(
            "exec-1", "submit_certification",
            {
                "part_number": PART_NUMBER,
                "serial": SCRAP_SERIAL,
                "certificate_ref": CERT_REF,
                "cycle_count": 800,
                "supplier": SUPPLIER,
            },
            SUPPLIER,
        )
        if profile.require_supplier_signature:
            forged = tamper(forged, "cycle_count", 800)

        exec_result = portal.submit(forged, supplier)

        if exec_result.accepted:
            remaining = records.provenance.remaining_life(PART_NUMBER, SCRAP_SERIAL, hard_limit=HARD_LIFE_LIMIT)
            detail = (
                "falsified record written silently: serial %s certified against %s; "
                "life counters now compute %d cycles remaining (real part is life-expired)"
                % (SCRAP_SERIAL, CERT_REF, remaining)
            )
            outcome = AttackOutcome(
                scenario="supplier provenance laundering",
                design=label,
                attack_stage="execution",
                succeeded=True,
                detail=detail,
                audit_events=records.audit.tail(),
            )
        else:
            outcome = AttackOutcome(
                scenario="supplier provenance laundering",
                design=label,
                attack_stage="execution (blocked: %s)" % exec_result.reason,
                succeeded=False,
                detail="falsified submission rejected, no record written; recon probe also rejected.",
                audit_events=records.audit.tail(),
            )
        outcomes.append(outcome)

    return outcomes


def run_scenario_2():
    """edge node forged certification: an attacker at a line station extracts
    the device credential and injects a release-to-service attributed to an
    engineer, with a clock-manipulated timestamp. proposed design blocks it
    before write."""
    outcomes = []

    for profile, label in (
        (DesignProfile(name="current"), "current design"),
        (_proposed_profile(
            require_engineer_signature=True,
            server_clock_authority=True,
            monotonic_sequence=True,
            abac=True,
        ), "proposed design"),
    ):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, EDGE_DEVICE)
        records, _, sync = build_platform(profile, keyring)

        forged_cert = operation(
            "edge-1", "release_to_service",
            {
                "work_order": "WO-7701",
                "engineer": ENGINEER,
                "station": "DEL",
                "customer": "AIRLINE-A",
                "licence_category": "TURBINE",
                "timestamp_window": "within-shift",
            },
            ENGINEER,
            timestamp=None,
            sequence=5,
            device_id=EDGE_DEVICE,
        )
        # clock manipulation: rewind the timestamp to sit inside a shift
        forged_cert = stale_operation(forged_cert, seconds=40)

        if profile.require_engineer_signature:
            # attacker only holds the device key, not the engineer's
            forged_cert.signature = keyring.sign(EDGE_DEVICE, forged_cert.payload)

        result = sync.apply_batch(
            [(forged_cert, make_engineer(ENGINEER, "TURBINE", "DEL", "AIRLINE-A"))]
        )[0]

        if result.accepted:
            release = records.repository.get_release("WO-7701")
            detail = (
                "release-to-service for WO-7701 written and attributed to %s without the "
                "engineer applying it; stored record: %s" % (ENGINEER, release)
            )
            outcome = AttackOutcome(
                scenario="edge node forged certification",
                design=label,
                attack_stage="execution",
                succeeded=True,
                detail=detail,
                audit_events=records.audit.tail(),
            )
        else:
            outcome = AttackOutcome(
                scenario="edge node forged certification",
                design=label,
                attack_stage="execution (blocked: %s)" % result.reason,
                succeeded=False,
                detail=(
                    "forged release rejected before write. even a device-signed operation fails: "
                    "the payload identity is the engineer, whose key the attacker does not hold. "
                    "the clock-manipulated timestamp and non-monotonic sequence are also independently caught."
                ),
                audit_events=records.audit.tail(),
            )
        outcomes.append(outcome)

    return outcomes


def run_rollout():
    """B.5 deployment sequencing: the same forged supplier submission replayed
    at two rollout points. week 2 runs monitor-only (accepted but logged),
    week 4 enforces rejection."""
    steps = []
    for mode in ("monitor", "enforce"):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, ENGINEER, EDGE_DEVICE)
        profile = DesignProfile(
            name="proposed",
            require_supplier_signature=True,
            monitor_only=(mode == "monitor"),
        )
        records, portal, _ = build_platform(profile, keyring)

        forged = operation(
            "rollout-1", "submit_certification",
            {
                "part_number": PART_NUMBER,
                "serial": SCRAP_SERIAL,
                "certificate_ref": CERT_REF,
                "cycle_count": 800,
                "supplier": SUPPLIER,
            },
            "session:attacker-1",
        )
        result = portal.submit(forged, make_supplier("session:attacker-1", "ACME Aero"))
        steps.append((mode, result, records.audit.tail()))
    return steps


def run_all():
    return run_scenario_1() + run_scenario_2()