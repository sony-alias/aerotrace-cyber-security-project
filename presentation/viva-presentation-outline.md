# Viva Presentation Outline — AeroTrace

Target: ~10–12 minutes, 10 slides.

## 1. System (1 min)
- AeroTrace: MRO maintenance records platform, DGCA CAR 145, two line stations + base hangar.
- Hybrid deployment: offline-capable tablets → edge sync node → cloud platform.

## 2. Architecture posture (2 min)
- Show C4 container diagram. One security-critical crossing: edge node → API gateway.
- Records service is the only writer to the data tier.
- Three decisions: offline edge sync, separate customer portal, KMS-backed HSM signing.

## 3. What the data is worth (1 min)
- Data classification matrix: release-to-service certification is the anchor row
  (C: Low, I: Critical, A: High).
- Signing over encryption is the headline control — justify from the matrix.

## 4. Security model choice (1 min)
- Biba for integrity, ABAC for licence-scoped authorization, RBAC as coarse layer,
  Zero Trust for service-to-service. Bell-LaPadula rejected and why.

## 5. Task 1 failure scenarios (2 min)
- Confidentiality: cross-tenant disclosure via broken object-level authorization.
- Integrity (the severe one): supplier provenance laundering.
- Availability: platform outage grounds aircraft.

## 6. Threat Scenario 1 — supplier (1.5 min)
- Attack graph: recon → initial access → execution → evasion → persistence → impact.
- Four of six stages have no detection control in the current design.

## 7. Threat Scenario 2 — edge node (1.5 min)
- Attack graph: physical access → credential access → clock manipulation → forged
  certification → persistence → impact.
- The offline-sync architecture is the enabler; timestamps accepted from a device
  the platform doesn't fully control.

## 8. Convergence (1 min)
- Both scenarios: "records assertions without proving who made them."
- Trust in data vs trust in the submitting actor; neither exploits a software defect.

## 9. Gap analysis + CVSS (1 min)
- Ten findings; two Critical, six High, two Medium.
- Highest score: supplier session-only binding (9.6).

## 10. Remediation + close (1 min)
- R-1: identity-bound signing (engineer HSM key, supplier signing, hardware device
  identity, hash-chained provenance, supporting detection).
- R-2: physical and monitoring controls at line stations.
- Implementation order and why R-1 is highest impact.

## Likely questions
1. "Why is confidentiality Low for a certification record?" — reading it causes no
   harm; forging it puts an unairworthy aircraft in the air.
2. "Why reject Bell-LaPadula?" — it's a confidentiality lattice for classified
   data; the severe failure here is falsification, not disclosure.
3. "Why the edge node?" — unreliable site connectivity; a single crossing carries
   every shop-floor record; it's why timestamps need server-side authority.
4. "Can R-1 really stop a physical insider?" — it converts a silent forgery into a
   detection event; a physically present attacker still can't forge a key that
   never leaves the HSM.
5. "What about recovery from a detected breach?" — hash-chained audit, WORM
   evidence store, manual fallback reconciliation, DR with the records DB cluster.
