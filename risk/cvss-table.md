# CVSS Analysis — AeroTrace MRO Records Platform

CVSS 3.1 base scores for the design weaknesses identified in B.3 Task 2 and the
gap analysis in B.4. Where a weakness has no CVE (it is a design property, not a
defect), the vector is derived from the realistic attack surface of the Task 2
scenarios and the asset CIA ratings from the classification matrix.

| ID | Finding | Attack vector | Vector string (CVSS 3.1) | Base score | Rationale |
|---|---|---|---|---|---|
| GAP-01 | Supplier submissions bound to session only | Network (internet portal) | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | 9.6 Critical | Authenticated remote attacker (compromised supplier account) silently alters integrity-critical data; scope change because downstream certification and ERP trust the record |
| GAP-02 | No reconciliation of certificate references to issuing authority | Network (internet portal) | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | 9.6 Critical | Same interface and preconditions; integrity impact is complete once the record is accepted |
| GAP-03 | Provenance stored as mutable rows | Network, but requires multi-submission pattern to be effective | AV:N/AC:H/PR:L/UI:N/S:U/C:N/I:H/A:N | 7.7 High | High complexity (persistence over weeks); no scope change; complete integrity loss |
| GAP-04 | Certification recorded as flag + username | Network (records service via sync/portal) | AV:N/AC:H/PR:L/UI:N/S:C/C:N/I:H/A:N | 8.7 High | Requires access to an approved inbound path (sync or supplier) or device credentials; scope change to downstream records and ERP |
| GAP-05 | Long-lived software device credentials | Local (device in uncontrolled facility) | AV:L/AC:H/PR:N/UI:N/S:C/C:H/I:H/A:N | 7.5 High | Attacker needs physical/OS access to extract credential; impact spans confidentiality and integrity of device identity and forwarded records |
| GAP-06 | Device-supplied timestamps trusted | Local (edge node) | AV:L/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:N | 8.3 High | Trivial for a physically present attacker; complete integrity impact on operation ordering and validation |
| GAP-07 | No behavioural baseline | Network | AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N | 4.3 Medium | Enables persistence but does not itself corrupt data; no scope change |
| GAP-08 | Verbose validation errors | Network | AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N | 4.3 Medium | Information disclosure of schema shape only |
| GAP-09 | No integrity metadata propagation | Network (internal) | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | 8.3 High | Trusted downstream logic acts on unverified provenance; integrity impact on certification decisions |
| GAP-10 | Line-station devices physically accessible | Physical | AV:P/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:N | 8.4 High | Physical access, no privileges required; high confidentiality and integrity impact on device and forwarded records |

## Score distribution

- Critical (9.0–10.0): GAP-01, GAP-02 (2 findings)
- High (7.0–8.9): GAP-03, GAP-04, GAP-05, GAP-06, GAP-09, GAP-10 (6 findings)
- Medium (4.0–6.9): GAP-07, GAP-08 (2 findings)

## Method notes

- **AV:N** for internet-facing portal weaknesses (Scenario 1); **AV:L / AV:P** for
  edge-node weaknesses (Scenario 2) to reflect the physically present attacker.
- **S:C** where the effect crosses a trust boundary into downstream certification,
  ERP push or another tenant's processing; **S:U** where it stays within the
  affected component.
- **C:N / I:H** reflects the matrix's dominance of integrity over confidentiality
  for the Critical-integrity asset rows.
- These are base scores. Environmental and temporal metrics are omitted for the
  simulated design.
