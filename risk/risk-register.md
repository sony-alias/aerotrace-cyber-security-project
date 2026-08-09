# Risk Register — AeroTrace MRO Records Platform

Risk rating = Likelihood × Impact, scored on a 5×5 matrix (1–5 each; product of 1–25).
Scores 1–4 Low, 5–9 Medium, 10–15 High, 16–25 Extreme.

| ID | Finding (gap) | Asset | Likelihood (1–5) | Impact (1–5) | Risk score | Rating | Owner | Treatment | Status |
|---|---|---|---|---|---|---|---|---|---|
| GAP-01 | Supplier submissions bound to session only, no per-organisation signing | Supplier certification submissions | 5 | 5 | 25 | Extreme | Quality Manager | Supplier-signed submissions; mandatory MFA; per-org signing credential | Open (R-1) |
| GAP-02 | No reconciliation of certificate references to issuing authority | Part provenance and serial history | 4 | 5 | 20 | Extreme | Quality Manager | Quarantine pending reconciliation against manufacturer / issuing authority | Open (R-1) |
| GAP-04 | Certification recorded as flag + username, no proof of authorship | Release-to-service certification | 3 | 5 | 15 | High | Accountable Manager | Engineer-bound HSM-backed signature verified before seal | Open (R-1) |
| GAP-05 | Long-lived software device credentials | Device credentials | 4 | 4 | 16 | Extreme | CISO / IAM | Hardware-backed device identity; short-lived certificate rotation; lifecycle revocation | Open (R-1) |
| GAP-06 | Device-supplied timestamps trusted; no sequence verification | Work order and task records | 3 | 4 | 12 | High | Engineering Manager | Server-side clock authority; monotonic server-assigned sequence numbers; bounded skew rejection | Open (R-1) |
| GAP-03 | Provenance stored as mutable rows | Part provenance and serial history | 3 | 4 | 12 | High | Quality Manager | Append-only hash-chained provenance; periodic chain verification | Open (R-1) |
| GAP-09 | No integrity metadata propagated to certification | Release-to-service certification | 3 | 4 | 12 | High | Quality Manager | Carry integrity metadata; prompt engineer where provenance unverified | Open (R-1) |
| GAP-10 | Line-station devices physically accessible in uncontrolled facilities | Device credentials / audit trail | 3 | 4 | 12 | High | Site Manager / CISO | Tamper-evident enclosures; short locks + biometric; enclosure-open alerting; file integrity monitoring | Open (R-2) |
| GAP-07 | No per-supplier / per-engineer behavioural baseline | Supplier submissions / certifications | 4 | 3 | 12 | High | SOC | Behavioural baselining; anomaly alerting on distribution shifts | Open (R-1) |
| GAP-08 | Verbose validation errors disclose schema shape | Supplier certification submissions | 3 | 2 | 6 | Medium | Engineering Manager | Normalise error responses; rate-limit validation failures | Open (R-1) |

## Definitions

- **Open** — gap accepted in the current (B.1) design; remediation proposed in B.5.
- **R-1** — addressed by Remediation R-1 (identity-bound signing) or its support.
- **R-2** — addressed by Remediation R-2 (physical and monitoring controls).

## Notes

- The Extreme rows (GAP-01, GAP-02, GAP-05) are the direct consequences of the
  convergence in B.3 Task 2: the platform records assertions without proving who
  made them. GAP-05 is rated Extreme for its impact on *both* confidentiality and
  integrity of device identity and its role in the persistence stages of Scenario 2.
- Residual risk is acceptable only in the current simulated design as the baseline
  against which the proposed design in B.4/B.5 is measured.
