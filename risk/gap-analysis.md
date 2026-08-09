# Gap Analysis — AeroTrace MRO Records Platform

Full analysis appears in **B.4** of `report/final-report.md`. This file summarises
the current-vs-proposed comparison for the repository structure required by the
assignment handbook.

## Current State

Certifications are recorded as a status flag plus a username; supplier submissions
are accepted on session authentication alone; part provenance is stored as mutable
database rows; device credentials are long-lived and stored in software;
device-supplied timestamps are accepted as submitted; validation is per-message
with no behavioural baseline.

## Proposed State

Identity-bound signing at the point of assertion: engineer-bound HSM signatures
verified before seal; supplier-signed submissions quarantined pending
reconciliation; hardware-backed device identity with short-lived certificates;
append-only hash-chained provenance; server-side clock authority, monotonic
sequence numbers and behavioural baselining.

## Gap Table

| ID | Gap | Current | Proposed | Severity | Remediation |
|---|---|---|---|---|---|
| GAP-01 | Supplier submissions bound to session only | Session auth, no org binding | Supplier-signed + MFA | Critical | R-1 |
| GAP-02 | No certificate reference reconciliation | Accepted as submitted | Quarantine + reconcile | Critical | R-1 |
| GAP-04 | Certification without proof of authorship | Flag + username | Engineer-bound HSM signature | High | R-1 |
| GAP-05 | Long-lived software device credentials | Software certs | Hardware identity + rotation | High | R-1 |
| GAP-06 | Device timestamps trusted | Accepted as submitted | Server clock authority | High | R-1 |
| GAP-03 | Provenance as mutable rows | Direct DB update | Hash-chained append-only | High | R-1 |
| GAP-09 | No integrity metadata propagation | Downstream trusts upstream | Carry integrity metadata | High | R-1 |
| GAP-10 | Physical device access | Unattended tablets | Tamper controls + alerting | High | R-2 |
| GAP-07 | No behavioural baseline | Per-message validation | Baseline + anomaly alerts | Medium | R-1 |
| GAP-08 | Verbose validation errors | Schema shape disclosed | Normalised errors | Medium | R-1 |

R-1 = identity-bound signing remediation; R-2 = physical and monitoring controls.
CVSS vectors and risk register: `risk/cvss-table.md`, `risk/risk-register.csv`.
