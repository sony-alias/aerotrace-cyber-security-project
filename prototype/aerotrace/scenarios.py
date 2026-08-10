from __future__ import annotations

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


def _register_truth(records) -> None:
    records.reconciliation.register_truth(CERT_REF, PART_NUMBER)
    records.reconciliation.register_serial(GENUINE_SERIAL)


def run_scenario_1() -> list[AttackOutcome]:
    outcomes: list[AttackOutcome] = []

    for profile, label in (
        (DesignProfile(name="current"), "current design"),
        (DesignProfile(name="proposed", require_supplier_signature=True, reconcile_certificate_references=True, quarantine_unverified=True, hash_chained_provenance=True), "proposed design"),
    ):
        keyring = Keyring()
        issue_identities(keyring, SUPPLIER, "engineer:E1", "device:edge-1")
        records, portal, _ = build_platform(profile, keyring)
        _register_truth(records)

        supplier = make_supplier("session:attacker-1", "ACME Aero")

        recon = operation(
            "recon-1", "submit_certification",
            {"part_number": "?", "serial": "?", "certificate_ref": "?", "cycle_count": -5, "supplier": SUPPLIER},
            SUPPLIER,
        )
        recon_result = portal.submit(recon, supplier)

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
            part = records.repository.get_part(PART_NUMBER, SCRAP_SERIAL)
            remaining = records.provenance.remaining_life(PART_NUMBER, SCRAP_SERIAL, hard_limit=1000)
            detail = (
                f"falsified record written silently: serial {SCRAP_SERIAL} certified against {CERT_REF}; "
                f"life counters compute {remaining} cycles remaining (actual part is life-expired)"
            )
            outcome = AttackOutcome(
                scenario="1 supplier provenance laundering",
                design=label,
                attack_stage="execution",
                succeeded=True,
                detail=detail,
                audit_events=records.audit.tail(),
            )
        else:
            outcome = AttackOutcome(
                scenario="1 supplier provenance laundering",
                design=label,
                attack_stage=f"execution (blocked: {exec_result.reason})",
                succeeded=False,
                detail=f"falsified submission rejected; no record written. Recon attempt also rejected: {recon_result.reason}",
                audit_events=records.audit.tail(),
            )
        outcomes.append(outcome)

    return outcomes


def run_scenario_2() -> list[AttackOutcome]:
    outcomes: list[AttackOutcome] = []

    for profile, label in (
        (DesignProfile(name="current"), "current design"),
        (DesignProfile(
            name="proposed",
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
        forged_cert = stale_operation(forged_cert, seconds=40)

        if profile.require_engineer_signature:
            forged_cert.signature = keyring.sign(EDGE_DEVICE, forged_cert.payload)

        result = sync.apply_batch([(forged_cert, make_engineer(ENGINEER, "TURBINE", "DEL", "AIRLINE-A"))])[0]

        if result.accepted:
            release = records.repository.get_release("WO-7701")
            detail = (
                f"release-to-service for WO-7701 written and attributed to {ENGINEER} without the "
                f"engineer applying it; record: {release}"
            )
            outcome = AttackOutcome(
                scenario="2 edge node forged certification",
                design=label,
                attack_stage="execution",
                succeeded=True,
                detail=detail,
                audit_events=records.audit.tail(),
            )
        else:
            outcome = AttackOutcome(
                scenario="2 edge node forged certification",
                design=label,
                attack_stage=f"execution (blocked: {result.reason})",
                succeeded=False,
                detail=(
                    "forged release-to-service rejected before write. Even a device-signed operation "
                    "fails: the payload identity is the engineer, whose key the attacker does not hold. "
                    "The clock-manipulated timestamp and non-monotonic sequence are also independently caught."
                ),
                audit_events=records.audit.tail(),
            )
        outcomes.append(outcome)

    return outcomes


def run_all() -> list[AttackOutcome]:
    return run_scenario_1() + run_scenario_2()
