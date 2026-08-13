# Task 3 of the report, as data. LAYERS is the defence-in-depth control
# inventory (four layers, five controls each) and TRACEABILITY maps each attack
# stage from the two scenarios to the control that would catch it. main.py
# prints both so the report's claims are backed by the demo output.

LAYERS = [
    (1, "Cryptographic and data", [
        "engineer-bound signature (HSM key tied to licence identity)",
        "supplier-signed submissions",
        "append-only hash-chained provenance",
        "AES-256-GCM at rest",
        "KMS key custody, rotation, lifecycle revocation",
    ]),
    (2, "Network and perimeter", [
        "mTLS between services",
        "API gateway + WAF + rate limits",
        "site VPN + server-side clock authority",
        "object-level tenant isolation",
        "egress control with short-lived credentials",
    ]),
    (3, "Host, application and endpoint", [
        "validation chain ordering (schema before crypto)",
        "ABAC authorization engine",
        "hardware-backed device identity / short-lived certs",
        "file integrity monitoring on the edge node",
        "tamper-evident enclosure + biometric screen locks",
    ]),
    (4, "Operational, managerial and monitoring", [
        "SIEM correlation + alerting",
        "behavioural baselining (per supplier / per engineer)",
        "SOAR playbooks + incident runbooks",
        "periodic access and certificate review",
        "append-only hash-chained audit pipeline",
    ]),
]

# (scenario, attack stage, proposed control, layer, prevent/detect/respond,
# residual risk after the control). mirrors the report's traceability matrix.
TRACEABILITY = [
    ("S1 supplier portal", "reconnaissance", "normalised errors, rate-limited validation failures", "L2", "Prevent", "Low"),
    ("S1 supplier portal", "initial access", "MFA + per-organisation signing credential", "L2", "Prevent", "High"),
    ("S1 supplier portal", "execution", "supplier-signed submissions, reconciliation quarantine", "L1", "Prevent/Detect", "Low"),
    ("S1 supplier portal", "defense evasion", "per-supplier behavioural baselining", "L4", "Detect", "Medium"),
    ("S1 supplier portal", "persistence", "append-only hash-chained provenance", "L1", "Prevent/Detect", "Low"),
    ("S1 supplier portal", "impact", "integrity metadata propagation, engineer prompt", "L1", "Prevent", "Low"),
    ("S2 edge node", "initial access", "tamper-evident enclosure, biometric locks", "L3", "Prevent/Detect", "Medium"),
    ("S2 edge node", "credential access", "hardware device identity, short-lived certs, FIM", "L3", "Prevent/Detect", "Low"),
    ("S2 edge node", "defense evasion", "server clock authority, monotonic sequence", "L2", "Prevent", "Low"),
    ("S2 edge node", "execution", "engineer-bound HSM signature verified before seal", "L1", "Prevent", "Low"),
    ("S2 edge node", "persistence", "lifecycle-triggered certificate revocation", "L4", "Prevent", "Low"),
    ("S2 edge node", "impact", "end-to-end signature verification, out-of-roster anomaly detection", "L1", "Prevent/Detect", "Low"),
]


def control_counts():
    return {number: len(controls) for number, _, controls in LAYERS}


def layers_map():
    return [(number, name, controls) for number, name, controls in LAYERS]


def traceability_rows():
    return list(TRACEABILITY)