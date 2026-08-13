# Advanced Cyber Security Assignment Report

**Course:** SS\*ZG681 / SE\*ZG681 — Advanced Cyber Security
**Programme:** BITS Pilani, Work Integrated Learning Programmes

## Cover Page

| Field | Value |
|---|---|
| Student 1 | Sony Alias |
| Student ID | 2024ab12522 |
| Student 2 | Athira S L |
| Student ID | 2024ab12530 |
| System selected | AeroTrace — maintenance records platform for an independent MRO organisation |
| Confidentiality statement | This report does not disclose proprietary or sensitive organizational information. It uses a realistic simulated enterprise architecture inspired by the airline and aerospace industry. All component names, data flows, risks and controls are generalised for academic purposes. |


## Executive Summary

AeroTrace is the maintenance records platform of an independent MRO organisation
approved under DGCA CAR 145. It records every physical intervention on customer
aircraft — tasks, component provenance and release-to-service certifications —
using offline-capable technician tablets that synchronise through a hardened edge
node to a cloud platform.

The severe failure mode is **integrity**: if a release-to-service record can be
forged or a component's provenance rewritten, an aircraft flies in a condition
nobody has verified, and the organisation's DGCA approval is at risk. Two
multi-stage attack scenarios are analysed: a compromised supplier account
laundering unapproved parts through the portal, and a physically present insider
forging certifications at an edge node. Both exploit the same root property — the
platform records assertions without proving who made them — and neither produces a
detectable signal in the current design.

A four-layer defence-in-depth architecture, a ten-finding gap analysis with CVSS
3.1 scoring (two Critical, six High, two Medium), and a single highest-impact
remediation are presented: **identity-bound signing** of every certification and
provenance-relevant submission, closing both attack chains at their earliest
irreversible point. A runnable prototype demonstrates both scenarios against the
current and proposed designs.

---

# B.1 Submission Form

| Field | Value |
|---|---|
| Student full name | Sony Alias, Athira S L |
| Student ID | 2024ab12522, 2024ab12530 |
| Years of professional experience | See cover page (WILP practitioners) |
| Current role | See cover page |
| Industry domain | Aviation maintenance (MRO) |
| Selected system name | AeroTrace |
| System type | Real / Anonymized / **Simulated** |

---

# B.2 Anchor — System and Threat Surface Blueprinting

## 1. System Description

AeroTrace is the maintenance records platform of an independent MRO organisation
approved under DGCA CAR 145, serving several airline customers from two line
stations and a base maintenance hangar. It records every physical intervention on
a customer aircraft: the task performed, the components removed and fitted, their
serial numbers and certification status, the inspections carried out, and the
licensed engineer's certification of release to service.

Technicians work from tablets in the hangar, which operate **offline** against a
cached local store and synchronise when connectivity returns. Component suppliers
submit certification data as structured records through an authenticated portal
rather than as scanned documents. Curated records and work-order status flow
onward to each customer airline's ERP, and to the compliance evidence store used
for DGCA audits and retention obligations.

### Who touches it

| Role | Privilege | Notes |
|---|---|---|
| Licensed Aircraft Maintenance Engineer | Certifies work; personally accountable | Can release an aircraft to service |
| Maintenance Technician | Logs tasks and inspections | Cannot release an aircraft |
| Planner | Schedules work packages | Against airline requirements |
| Quality and Compliance Staff | Prepares audit evidence; investigates discrepancies | Accountability role for records |
| Component Supplier | Submits part certification data | External; data is trusted on arrival |
| Airline Customer Representative | Views status of own fleet only | Must never see another airline's records |
| DGCA Auditor | Requests retained airworthiness evidence | Scoped, read-only export |

Each of these is a different privilege level, which is why role-based access alone
is not enough.

### What goes wrong

The severe failure is **integrity**, not disclosure. If a release-to-service record
can be forged or altered — a certification applied without the engineer, an
inspection marked complete that never happened, a component's provenance rewritten
to launder an unapproved part — then an aircraft flies in a condition nobody has
actually verified, with paperwork asserting otherwise. The organisation's DGCA
approval, and its right to operate at all, rests on those records being
trustworthy.

- **Availability** failure grounds aircraft, because an aircraft cannot legally
  depart without its release certificate.
- **Confidentiality** failure means one airline customer's fleet reliability data
  is exposed to a competitor.

## 2. Runtime Architecture

Three deployment decisions shape the platform's trust structure:

1. **Technician tablets do not communicate directly with the cloud.** Each site
   operates a hardened edge sync node that buffers queued operations while the
   site link is unavailable and forwards them in authenticated batches. Hangars
   and line stations have unreliable connectivity, and maintenance work cannot
   pause for a network outage — but the consequence is that a single crossing,
   from edge node to API gateway, carries every certification and inspection
   record produced on the shop floor. This crossing is therefore the platform's
   most security-critical boundary and receives mutual authentication, replay
   protection and server-side clock authority rather than trusting device
   timestamps.
2. **The customer status portal is a container distinct from the workshop
   application.** They serve different populations across different boundaries:
   internal staff over corporate identity on a trusted network versus
   tenant-scoped data to representatives of competitor airlines over the
   internet.
3. **All signing and verification is delegated to a KMS-backed HSM.** Signing
   keys are generated in the HSM, are non-exportable, and are bound to identity —
   engineer, device or supplier — rather than shared.

### Containers

The split shown is the hybrid boundary: on-premise devices sit in buildings with
people walking around them; everything else sits in a datacentre reached only over
a network.

| # | Container | Technology | Responsibility | Location |
|---|---|---|---|---|
| 1 | Technician tablet app | Managed Android/iOS, embedded SQLite | Records tasks, inspections and certifications offline; queues operations | On-prem (device) |
| 2 | Station edge sync node | Small Linux server per site | Buffers tablet traffic when the WAN link is down; forwards batches upstream | On-prem |
| 3 | API gateway | Managed gateway + WAF | Single ingress; auth enforcement, rate limits, schema checks | Cloud |
| 4 | Workshop application | Web app | Planners and quality staff manage work packages and audit evidence | Cloud |
| 5 | Sync and reconciliation service | Microservice | Applies queued operations, resolves conflicts, rejects illegal state transitions | Cloud |
| 6 | Records service | Microservice | Owns certification logic; applies and verifies release-to-service signatures | Cloud |
| 7 | Maintenance records database | PostgreSQL cluster | Work orders, part serials, life data, certification history | Cloud |
| 8 | Supplier portal service | Web + API | Accepts structured part certification submissions from suppliers | Cloud |
| 9 | ERP integration service | Scheduled worker | Pushes curated records to each airline customer's M&E/ERP | Cloud |
| 10 | Audit and evidence pipeline | Append-only log service | Hash-chains security and certification events | Cloud |
| 11 | Compliance evidence store | Object storage, WORM | DGCA retention; immutable archive | Cloud |
| 12 | Customer status portal | Web app | Airline customers view their own fleet only | Cloud |

External systems (context diagram, not containers): enterprise identity provider,
cloud KMS/HSM, supplier organisations, airline M&E/ERP systems (AMOS, TRAX,
Ramco), DGCA, and the SIEM if it is a managed service.

**Judgement calls.** The records store and parts catalogue are one database
container with two schemas (they deploy and fail together). Sync is its own
service so conflict resolution is visible as a security-relevant concern. The
tablet's embedded database is folded into container 1. Twelve containers is at the
stated ceiling; the customer status portal is the easiest merge into the workshop
application if the context diagram becomes crowded.

## 3. C4 Diagrams

The C4 model describes the system at four zoom levels. AeroTrace uses Levels 1–3.

![System Context](figures/c4-context.png)

The system **context diagram** shows AeroTrace as a black box surrounded by its
seven actors (engineers, technicians, planners, quality staff, suppliers, airline
customers, DGCA) and the external systems it depends on. Every arrow crossing the
system boundary is an entry point an outsider can reach — the supplier flow, the
airline flow and the outbound ERP flow are three unrelated ways in, and each is
where an attack scenario begins.

![Containers](figures/c4-container.png)

The **container diagram** shows the on-premise box (two containers in buildings
where people walk past them) and the cloud box (everything else). The single arrow
between them — edge node to API gateway — is the most security-critical crossing,
because everything a technician does in a hangar travels down it. Notice that the
records service is the only container touching the database; no other service, and
certainly no device, writes directly to the data tier.

![Records Service Components](figures/c4-component.png)

The **component diagram** shows the records service's internal validation chain —
a pipeline whose order matters: schema before signature before replay before
authorization. Each stage is cheap relative to the next and assumes the previous
one passed. Two domain managers (certification and provenance) mirror the two
integrity threats. Five arrows converge on the audit emitter, which is where
detection opportunities come from. The repository is a chokepoint: nothing reaches
the database except through it.

## 4. Data Flow Mapping

| # | Source | Destination | Protocol | Data | Boundary crossed | Security requirement |
|---|---|---|---|---|---|---|
| 1 | Technician tablet | Station edge sync node | mTLS over hangar wifi | Queued task records, inspection results, signature blocks | Device → station LAN | Device certificate, signed operations, idempotency keys |
| 2 | Station edge sync node | Sync service | mTLS over site VPN | Batched sync operations | On-prem → cloud | Mutual auth, replay protection, server-side clock authority |
| 3 | Sync service | Records service | gRPC + mTLS | Validated operation set | Internal | Service identity, schema validation, state-transition rules |
| 4 | Records service | Records database | TLS DB connection | Work orders, serials, life data | Application → data | Encryption at rest, least privilege, no direct human access |
| 5 | Records service | KMS/HSM | KMS API | Signing and verification operations | Platform → key service | Key custody, no key export, full audit of key use |
| 6 | Records service | Audit pipeline | Internal API | Certification and security events | App → audit | Append-only, hash-chained, tamper-evident |
| 7 | Audit pipeline | Compliance evidence store | Internal | Immutable records | Audit → archive | Object lock, retention lock, restricted read |
| 8 | Supplier organisation | API gateway → supplier portal | HTTPS + OAuth client credentials | Structured part certification data | Internet → platform | Strong auth, strict schema validation, rate limits, supplier scoping |
| 9 | Supplier portal | Records service | mTLS | Accepted part records | Internal | Provenance tagging, quarantine before acceptance |
| 10 | ERP integration service | Airline M&E/ERP | mTLS, scheduled | Curated work orders and release records | Platform → customer | Short-lived credentials, per-tenant scoping, egress control |
| 11 | Airline customer user | Customer status portal | HTTPS | Own-fleet status only | Internet → platform | SSO, MFA, tenant isolation at object level |
| 12 | Planner / quality staff | Workshop application | HTTPS | Work packages, audit evidence | Corporate → cloud | SSO, MFA, RBAC plus attribute checks |
| 13 | API gateway | Identity provider | OIDC | Tokens, claims | Platform → identity | Token validation, short TTL, audience checks |
| 14 | All services | SIEM | Syslog/API | Access and security logs | Platform → SOC | Tamper-resistant, near-real-time forwarding |
| 15 | Compliance evidence store | DGCA auditor | HTTPS export | Retained records | Platform → regulator | Read-only, scoped, export itself audited |

**Trust boundaries.** The trust boundaries fall where the on-prem/cloud split
falls physically: the tablet and the station node sit in buildings with people
walking around them, while everything else sits in a datacentre reached only over
a network. In the table, rows where the boundary column says "internal" are
lower-risk; rows that cross from the internet (8, 11), from a device (1, 2), or
out to a third party (10, 14, 15) are where attack scenarios come from. The
on-prem/cloud crossing (row 2) is the single most security-critical boundary:
every certification and inspection record produced on the shop floor travels down
it. Outbound rows matter as much as inbound ones — the ERP push and the regulator
export are exfiltration paths in disguise.

## 5. Data Classification Matrix

The matrix converts "we have data" into a set of ranked, owned, regulated assets
that the later sections point at. It is the hinge between B.2 and everything after
it: Task 1's failure scenarios draw from the highest-rated rows, Task 3's
defence-in-depth controls map to specific assets, and the CVSS scoring in B.4 uses
the confidentiality / integrity / availability ratings to justify severity.

| Asset / data element | Description | Criticality | Confidentiality impact | Integrity impact | Availability impact | Owner | Regulation / policy | Retention | Controls required |
|---|---|---|---|---|---|---|---|---|---|
| Release-to-service certification record | Engineer's signed assertion that an aircraft is airworthy and may depart | **Critical** | Low | **Critical** | High | Accountable Manager / Quality Manager | CAR 145.A.45 record-keeping | ≥ 2 years after release to service | Cryptographic signature bound to engineer, immutable audit, object-level access control |
| Part provenance and serial history | Certified history of a component: serial, certificate references, installation/removal | **Critical** | Low | **Critical** | High | Quality Manager | CAR 145.A.55 component records | Life of component + mandated retention | Append-only hash-chained history, supplier-signed submissions, no in-place update |
| Life-limited component counters | Accumulated cycles / hours against hard limits | **Critical** | Low | **Critical** | High | Engineering Manager | CAR 145.A.55 | Life of component | Hash chain, reconciliation, no silent update |
| Work order and task records | Scheduled and performed maintenance tasks | High | Moderate | High | Moderate | Maintenance Manager | CAR 145.A.55 | ≥ 2 years | RBAC + ABAC, tamper-evident audit trail |
| Supplier certification submissions | Structured certification data submitted by suppliers | High | Low | High | Moderate | Quality Manager | CAR 145.A.42 | As underlying record | Schema validation, quarantine, supplier-signed, reconcile to issuing authority |
| Airline customer fleet data | Reliability, defect and cost data scoped per airline | High | **High** | Moderate | Moderate | Account Manager / DPO | Contract + DPDP Act | Contract term + legal hold | Tenant isolation at object level, MFA, egress control |
| Engineer identity and licence data | Names, licence category, validity, assignment | High | High | Moderate | Moderate | HR / IAM | DPDP Act | Employment + mandated retention | Encryption at rest, least privilege, ABAC on licence attributes |
| Security and audit logs | Security and certification events, hash-chained | High | Moderate | **High** | Moderate | CISO / SOC | CAR 145 + security policy | Defined retention (≥ 1 year, longer for incidents) | Append-only, tamper-evident, forward to SIEM off-platform |
| Signing key material | Private keys bound to engineers, devices and suppliers | **Critical** | **Critical** | **Critical** | Moderate | CISO / KMS Administrator | Security policy | Per key lifecycle policy | HSM custody, non-exportable, rotation, revocation on lifecycle events |

**Note on shapes.** High criticality does not mean High everywhere. The
release-to-service certification row is the clearest case: confidentiality is
genuinely Low (reading it causes little harm), integrity is Critical (a forged
record puts an unairworthy aircraft in the air), and availability is High (an
aircraft cannot depart without it). That row, on its own, justifies the choice of
signing over encryption as the headline control. It contrasts with airline
customer fleet data, which is High confidentiality / moderate integrity — a
different shape, demanding different controls.

## 6. Compliance and Regulatory Boundary

| Data / process | Regulation / policy | Where it applies | Consequence |
|---|---|---|---|
| Release-to-service certification | DGCA CAR 145.A.45 | Records must support the release of an aircraft | A forged record threatens the authorisation to operate |
| Part provenance and component records | DGCA CAR 145.A.55 | Every component with a life limit or certification history | Long retention means attackers have years to reach the records |
| Engineer identity and licence data | DPDP Act | Personal data of employees processed by the platform | Consent, purpose limitation and security of personal data |
| Airline customer fleet data | Contractual confidentiality | Cross-tenant isolation between competitor carriers | Breach triggers penalties and account loss |
| Audit and security logs | CAR 145 + internal security policy | Records relied on for investigation and DGCA audit evidence | Must be tamper-evident and retained |

**Verification caveat.** CAR 145 retention figures and DPDP Act obligations should
be confirmed against current sources before final submission; the values above are
plausible and cited as assumptions in the References section.

---

# B.3 Apply — Advanced Cyber Security Engineering Pipeline

## Task 1: CIA Asset Valuation and Cryptographic Policy

### Confidentiality Failure Scenario

An attacker obtains a valid session for a customer representative account belonging
to one airline and, exploiting an **object-level authorization defect** in the
customer status portal, retrieves work order and defect history belonging to a
second, competing airline.

The exposed data reveals recurring component failures across that carrier's fleet,
its unscheduled removal rates, and the cost profile of its maintenance programme.
The harm is commercial rather than operational. AeroTrace's business model depends
on competing carriers being willing to place their fleets with the same independent
organisation; that willingness rests on contractual confidentiality guarantees. A
single cross-tenant disclosure during a contract renewal cycle is sufficient to
lose the account and to trigger contractual penalty clauses. Engineer personal and
licence data, held under the DPDP Act, presents a parallel but smaller exposure.

### Integrity Failure Scenario

This is the platform's severe failure mode. A component supplier account is
compromised and used to submit a structured certification record for a turbine
component whose true accumulated cycle count is close to its hard life limit. The
submitted record understates the count and references an airworthiness certificate
belonging to a different, genuine component of the same part number.

Because the platform accepts supplier submissions on the strength of an
authenticated session alone, and because part provenance is stored as a mutable
database row rather than an append-only signed history, the falsified record is
written without contradiction. The component is subsequently fitted to a customer
aircraft. The provenance manager computes remaining life from the falsified counter
and reports the component as well within limits. The maintenance programme schedules
no inspection. A licensed engineer, relying on the platform's record, certifies the
release to service — and the aircraft flies on a part whose true condition nobody
has verified.

The attack is invisible because the platform cannot distinguish a true assertion
from a false one made through the correct interface. Discovery is unlikely to come
from the system at all: it comes from physical inspection, an in-service failure,
or an investigation started elsewhere in the supply chain.

### Availability Failure Scenario

The cloud platform becomes unreachable during a period of concentrated line-station
activity. Technician tablets continue to record work offline, which limits the
immediate operational damage, but no certification can be sealed, no work order can
be closed, and no release record can be issued. An aircraft cannot legally depart
without a valid release to service. Aircraft therefore remain on the ground until
either the platform recovers or the organisation invokes a manual fallback process,
which is slower and produces records that must later be reconciled.

Extended unavailability also delays evidence production for DGCA audit requests,
which carries regulatory rather than merely commercial consequence.

### Business Impact

| Dimension | Impact |
|---|---|
| Safety | An unairworthy component or an unverified release places an aircraft and its occupants at risk. This is the impact against which all others are secondary. |
| Regulatory | DGCA CAR 145 approval is conditional on the integrity of maintenance records. A demonstrated records-integrity failure is not a fine but a threat to the organisation's authorisation to operate at all. |
| Legal and contractual | Falsified airworthiness records expose the organisation and named individuals to liability. Cross-tenant disclosure breaches customer confidentiality agreements. |
| Operational | Aircraft on ground, disrupted maintenance schedules, and — following any suspected falsification — a fleet-wide records audit and physical re-inspection of affected components. |
| Financial | Direct AOG costs, contractual penalties, re-inspection expense, and loss of customer accounts. |
| Reputational | An independent MRO's asset is trust. Once records are shown to be forgeable, every record it has ever issued is retrospectively in question. |

The regulatory dimension is existential rather than proportional, which is why the
platform is designed around integrity assurance in preference to confidentiality
controls.

### Security Model Selection

| Model | Adopted | Rationale |
|---|---|---|
| **Biba** | Yes | The platform's critical dimension is integrity, and Biba is the model built for it. Its "no read up" constraint formalises the requirement that certified records must not be derived from lower-integrity sources: supplier submissions and unverified field data are quarantined and validated before they may influence a certified record. This directly addresses the provenance-laundering scenario. |
| **ABAC** | Yes | Roles cannot express the authorisation rule the domain actually requires. Permission to certify depends on the engineer's licence category covering the aircraft type, current licence validity, assignment to that customer, and presence at that station. ABAC evaluates user, object, action and context together; RBAC alone cannot, and the gap is exactly the broken object-level authorization pattern behind the confidentiality scenario. |
| **RBAC** | Yes, as a coarse layer | Retained beneath ABAC as a first-pass filter separating technician, engineer, planner, quality and customer capabilities. It answers what kind of action a user may perform, never which record they may perform it on. |
| **Zero Trust** | Yes | Network position proves nothing in this architecture. The edge sync node sits inside a hangar but forwards data from devices in shared crew rooms; service-to-service calls inside the cloud platform are no more inherently trustworthy than external ones. Every request is authenticated and authorised on its own merits, with mutual TLS between all services and short-lived credentials throughout. |
| **Bell-LaPadula** | No | Rejected. Bell-LaPadula is a confidentiality model developed for hierarchical military classification, enforcing "no read up, no write down" to prevent disclosure across clearance levels. AeroTrace's data is not hierarchically classified, and its severe failure mode is falsification rather than exposure. Applying it would impose lattice constraints that do not match the domain while leaving the integrity problem unaddressed. |

### Cryptographic Policy

| Dimension | Policy |
|---|---|
| **Data at rest** | AES-256-GCM for the records database, the compliance evidence store and the tablet's embedded local store. The compliance evidence store additionally uses write-once storage with a retention lock preventing deletion within the DGCA retention period. |
| **Data in transit** | mTLS between all services, TLS 1.3 for all internet-facing flows, site VPN between on-prem and cloud. |
| **Data in use** | Signing key material is never present in application memory; all signing and verification operations are delegated to the HSM. Sensitive fields are minimised in application logs and excluded from error traces. |
| **Record authenticity** | Release-to-service certifications are signed with a private key bound to the licensed engineer's identity and licence reference, held in an HSM-backed key store and invoked through the signing client. Part provenance history is maintained as an append-only hash chain, so any retrospective alteration breaks verification. Supplier submissions are signed by the supplier's own credential and retained with the record as evidence of origin. |
| **Key management** | Centralised KMS with HSM backing. Signing keys are generated in the HSM and are non-exportable. Engineer keys are revoked on licence expiry, suspension or termination. Rotation is automated with an overlap period so that historical signatures remain verifiable after rotation. |
| **Certificate lifecycle** | Short-lived certificates for devices and services, automatically renewed. Device certificates are bound to hardware identity and revoked on decommissioning or reported loss. A certificate revocation check is enforced at the edge node and at the API gateway rather than only at issuance. |
| **Logging and audit** | Every signing operation, verification failure, certificate anomaly and key-lifecycle event is recorded to the append-only audit pipeline, hash-chained, and forwarded off-platform to the security monitoring service. Audit records are readable by the security operations and quality functions and modifiable by neither. |

The engineer-bound signature on the release-to-service certification is the
distinctive control; it deserves its own row rather than being buried under key
management. The three failure scenarios are each traceable to a row of the
classification matrix: the confidentiality scenario to *airline customer fleet
data*, the integrity scenario to *part provenance and serial history* and
*life-limited component counters*, and the availability scenario to
*release-to-service certification records*.

## Task 2: Multi-Stage Threat Vectors and Attack Graphs

### Method note

Threat modelling here is thinking like the attacker before the attacker does: for
each scenario the question is "if I wanted to cause the failure described in Task
1, how would I actually do it, step by step, with what I could realistically
obtain?" The stages are the defensive surface — a chain of six stages fails if any
one is reliably detected or blocked. Stages are named using the MITRE ATT&CK
vocabulary (reconnaissance, initial access, execution, defense evasion,
persistence, credential access, impact) without forcing every tactic onto every
scenario. The two scenarios exercise different entry points, different weaknesses,
and different CIA dimensions: one attacks trust in **data** through the internet
supplier portal; the other attacks trust in the **submitting actor** through a
physically accessible edge device.

### Threat Scenario 1 — Supplier submission compromise and provenance laundering

**Entry point.** The supplier portal — an internet-facing path accepting data from
organisations AeroTrace does not control.

**Threat actor.** A financially motivated component supplier acting in bad faith,
submitting through its own legitimate portal credentials. The commercial incentive
is the price difference between certified and uncertified components: an actor who
can make cheap, expired or condemned parts appear airworthy on the record realises
that margin on every shipment. A secondary variant is an external attacker
operating through a compromised supplier account — obtained by credential
stuffing, a phished password, or collusion with an insider at a small supplier
with weak internal controls — though such an actor can falsify records without
being able to ship parts, so the motive shifts from fraud to sabotage or
extortion. In both variants, capabilities are ordinary: no zero-day exploitation
or specialised tooling is required, because the attack works entirely within the
platform's intended interface.

**Objective.** Introduce unapproved, time-expired or previously scrapped components
into the airworthy parts pool with provenance records that withstand routine
inspection, realising the price difference between uncertified and certified
components.

**Affected assets.** Part provenance and serial history (Critical integrity),
life-limited component counters (Critical integrity), supplier certification
submissions (High integrity), and — downstream — release-to-service certifications
issued in reliance on the falsified data.

**Lateral movement assumptions.** No lateral movement is required. The attacker
operates entirely through an intended interface (the supplier portal) using an
account that already has the privilege to submit certification records. The value
of the attack is that it needs no foothold inside the cloud platform; the falsified
data reaches downstream components — provenance manager, certification manager, ERP
push — through normal data flow. This is stated explicitly: an absence of lateral
movement is itself the point of the scenario.

**Attack graph.**

![Attack graph — supplier scenario](figures/attack-graph-scenario-1.png)

| Stage | Attacker action | Target component | Weakness exploited | Evidence / logs | Detection control | Mitigation |
|---|---|---|---|---|---|---|
| **Reconnaissance** | Study submission schema, accepted certificate reference formats and validation error responses using a legitimate supplier session | Supplier Portal Service | Verbose validation errors disclose accepted field formats and reveal which checks exist | Portal access logs showing repeated malformed submissions from one supplier | None in current design — activity is indistinguishable from a supplier learning the interface | Normalise error responses; rate-limit validation failures per supplier account |
| **Initial access** | Authenticate to the supplier portal using the supplier's own legitimate credentials | API Gateway → Supplier Portal Service | Supplier authentication relies on a shared account credential with no binding to a submitting organisation's signing key; a correctly authenticated party is trusted unconditionally | Authentication logs indistinguishable from routine access | **None in current design** — the actor is who they claim to be | Per-organisation signing credential required alongside session authentication, making submissions non-repudiable; MFA and impossible-travel alerting as secondary controls against the account-compromise variant |
| **Execution** | Submit a certification record whose serial number and airworthiness certificate reference belong to a genuine component, attached to a different physical part | Supplier Portal Service → Records Service (Provenance Manager) | Submissions are accepted on session authentication alone; no cryptographic binding of the record to the supplier, and no reconciliation against the certificate's issuing source | Submission record in the records database | None in current design — a well-formed submission from an authenticated supplier is byte-for-byte indistinguishable from a legitimate one | Supplier-signed submissions; quarantine pending reconciliation against issuing authority or manufacturer data |
| **Defense evasion** | Keep submission volume, part values and cadence within the supplier's established norms | Supplier Portal Service | No behavioural baseline exists per supplier; validation is per-message rather than per-pattern | Aggregate submission history, unqueried | None in current design | Per-supplier behavioural baselining; anomaly alerting on distribution shifts rather than individual records |
| **Persistence** | Repeat across multiple submissions over several weeks, establishing falsified serials as accepted history | Maintenance Records Database | Provenance stored as mutable rows; earlier records can be referenced and built upon without integrity verification | Database rows with no verification chain | None in current design | Append-only hash-chained provenance history; periodic chain verification job |
| **Impact** | Component is fitted; life counters compute from falsified baseline; no inspection scheduled; release to service certified against the record | Provenance Manager → Certification Manager | Downstream logic trusts upstream data unconditionally — no integrity assertion travels with the record | Maintenance recommendation and release record | Physical inspection, in-service failure, or external supply-chain investigation | Integrity metadata carried through to certification; engineer prompted where provenance lacks verified signature |

**Detection opportunities.** Reconciliation mismatches between submitted
certificate references and issuing-authority or manufacturer records; duplicate
serial numbers appearing against different physical components; statistical
outliers in per-supplier submission behaviour, such as shifts in the distribution
of reported cycle counts or an unusual concentration of high-value part numbers;
and physical inspection findings that contradict the recorded provenance. Supplier
authentication anomalies — new device, impossible travel, credential-stuffing
patterns at the gateway — detect only the compromised-account variant; they offer
nothing against a supplier acting in bad faith through its own credentials.

**Existing weaknesses.**

1. Submissions are accepted on the strength of authentication alone. The platform
   performs no verification that a submitted record corresponds to a real
   component or a genuine certificate, so a correctly authenticated party is
   trusted unconditionally. Submissions carry no cryptographic binding to the
   submitting organisation, so a supplier can later repudiate a falsified record
   by claiming account compromise
2. No reconciliation of submitted certificate references against any external
   source of truth.
3. Part provenance stored as mutable database rows rather than append-only signed
   history.
4. No per-supplier behavioural baseline; validation is per-message.
5. Verbose validation errors disclosing the shape of the accepted schema.
6. No integrity metadata propagated from provenance record to downstream
   certification decision.

The defining characteristic of this scenario is that **five of six stages have no
detection control** in the current design. The attack is not evaded — it is
invisible, because the platform cannot distinguish a true assertion from a false
one made through the correct interface, and the party making the assertion is
legitimately authorised to use that interface.

### Threat Scenario 2 — Edge node compromise and forged certification

**Entry point.** The station edge sync node — physically located at a line station,
forwarding everything the shop floor produces.

**Threat actor.** A physically present insider — a contractor, a departing employee,
or an individual with crew-room access at a line station. Motive is concealment
rather than financial gain: making work appear complete and certified to meet a
turnaround commitment, or to conceal work that was skipped or performed improperly.

**Objective.** Inject a release-to-service certification that no licensed engineer
applied, or alter queued operations before synchronisation, so the platform's
permanent record asserts work that did not occur.

**Affected assets.** Release-to-service certifications (Critical integrity), work
order and task records (High integrity), device credentials (Critical
confidentiality and integrity), and the security audit trail insofar as the
attacker can influence what it records.

**Lateral movement assumptions.** Lateral movement is confined to the edge network.
The attacker moves from an unattended device or the edge node itself to the node's
credential store and its queued operation buffer — all within the line station's
LAN, a boundary the organisation does not physically control. No further movement
is needed: the extracted device credential authenticates the node to the cloud
gateway, and the falsified certification travels downstream (records service,
database, ERP push) through normal sync. Server-side movement is unnecessary
because the platform's validation chain has no step capable of distinguishing an
authentic certification from a fabricated one.

**Attack graph.**

![Attack graph — edge node scenario](figures/attack-graph-scenario-2.png)

| Stage | Attacker action | Target component | Weakness exploited | Evidence / logs | Detection control | Mitigation |
|---|---|---|---|---|---|---|
| **Initial access** | Obtain physical access to the station edge sync node, or to an unattended tablet in a crew room | Station Edge Sync Node / Technician Tablet App | Line stations are shared airport facilities outside the organisation's physical control; devices are not consistently attended or locked | Physical access records, where they exist; device unlock events | Device inactivity alerts; tamper switches on the edge node — neither currently implemented | Enforced short screen locks with biometric unlock; tamper-evident enclosure; alerting on enclosure opening |
| **Credential access** | Extract the device certificate and service credentials that authenticate the node to the cloud gateway | Station Edge Sync Node | Device credentials are long-lived and stored in software rather than in a hardware security element | Credential file access, if audited at OS level | Host-level file integrity monitoring — not currently deployed | Hardware-backed device identity; short-lived certificates with automated rotation; non-exportable keys |
| **Defense evasion** | Manipulate the local system clock and sequence values so injected operations appear to originate within a legitimate work window | Station Edge Sync Node → Sync and Reconciliation Service | Offline operation forces the platform to accept device-supplied timestamps; sequence continuity is not independently verified | Sync batch metadata showing timestamp discontinuity, if compared | None in current design — timestamps are accepted as submitted | Server-side clock authority; monotonic server-assigned sequence numbers; rejection of operations outside a bounded skew window |
| **Execution** | Inject a queued operation containing a release-to-service certification attributed to a licensed engineer | Sync Service → Records Service (Certification Manager) | Certification is recorded as a status flag plus a username; nothing cryptographically binds the assertion to the engineer who supposedly made it | Certification record in the database, indistinguishable from a genuine one | None in current design — this is the central weakness of the platform | Engineer-bound signature applied on the certifying device using a key held in a hardware element and tied to licence identity; signature verified before the record is sealed |
| **Persistence** | Retain the extracted device credential, which remains valid across reboots and staff changes | Station Edge Sync Node | No credential rotation on personnel change; no binding of device credential to a specific authorised operator | Credential remains present in certificate inventory | Certificate inventory review — periodic at best | Automated short-lived certificates; revocation triggered by personnel and asset lifecycle events |
| **Impact** | Falsified certification reaches the records service, passes validation, and is written to the permanent record and forwarded to the customer's ERP | Records Service → Records Database → ERP Integration Service | Validation chain has no step capable of distinguishing an authentic certification from a fabricated one | Release record; ERP push confirmation | Statistical review of certification patterns per engineer — not currently performed | End-to-end signature verification at the records service; anomaly detection on certifications outside an engineer's roster, station or licence scope |

**Detection opportunities.** Timestamp discontinuities between edge batch metadata
and server-side receipt time; certifications attributed to an engineer outside
their roster window, assigned station, or licence category; device certificate use
from an unexpected network origin; volume or timing anomalies in sync batches; and
file integrity monitoring on the edge node's credential store.

**Existing weaknesses.**

1. Release-to-service certification recorded as a status flag and username, with
   no cryptographic proof of authorship.
2. Device credentials long-lived and stored in software rather than hardware.
3. Device-supplied timestamps accepted without server-side clock authority.
4. No independent verification of sequence continuity in offline batches.
5. Line-station devices physically accessible in facilities the organisation does
   not control.
6. No behavioural baseline for certification activity per engineer.
7. No credential rotation triggered by personnel or asset lifecycle events.

### Convergence

Both scenarios exploit the same underlying property: **the platform records
assertions without proving who made them.** Scenario 1 attacks trust in submitted
data; Scenario 2 attacks trust in the submitting actor. Neither requires exploiting
a software defect — both operate entirely through intended interfaces, which is why
neither produces a detectable signal in the current design. This convergence is the
basis of the gap analysis in B.4 and determines the highest-impact remediation
identified in B.5.

### Prototype demonstration

The runnable prototype (`prototype/`, pure Python standard library) implements the
validation chain and both attack chains. Against the current design both attacks
succeed silently; against the proposed design both are blocked at the execution
stage:

```
Result: current design blocks 0/2 scenarios; proposed design blocks 2/2
```

## Task 3: Defense-in-Depth Architecture

Defense-in-depth places controls at multiple stages so no single failure is fatal:
an attack with six stages fails if any one is reliably detected or blocked. Each
layer below maps to assets from the classification matrix and to the two attack
scenarios in Task 2.

### Layer 1 — Cryptographic and Data Security Controls

| Control | Purpose | Threat addressed | Evidence expected |
|---|---|---|---|
| Engineer-bound release-to-service signature | Prove authorship of every certification; HSM-backed key tied to licence identity | Scenario 2 execution (forged certification) | Crypto policy; signature verified before seal |
| Supplier-signed structured submissions | Bind each submission to the submitting organisation | Scenario 1 execution (laundered provenance) | Per-organisation signing credential; verification at provenance manager |
| Append-only hash-chained provenance | Make retrospective alteration break verification | Scenario 1 persistence | Chain verification job; no in-place update path |
| AES-256-GCM encryption at rest | Protect records database, evidence store, tablet store | Confidentiality (customer fleet data, engineer data) | Data flow mapping, KMS policy |
| KMS/HSM key custody | Non-exportable keys, rotation, revocation on lifecycle events | Key compromise | Key lifecycle policy, audit of key use |
| Integrity metadata propagation | Carry provenance integrity status through to certification | Scenario 1 impact | Data flow table, certification prompt |

### Layer 2 — Network and Perimeter Controls

| Control | Purpose | Threat addressed | Evidence expected |
|---|---|---|---|
| mTLS between all services | Service identity; no implicit trust in the network | Scenario 1 initial access via gateway | mTLS config on gRPC flows |
| API gateway + WAF | Single ingress; rate limits, schema checks | Reconnaissance, credential stuffing | Gateway policy, flow row 8 |
| Site VPN + server-side clock authority | Secure on-prem→cloud crossing; reject manipulated timestamps | Scenario 2 defense evasion | Replay guard, bounded skew rejection |
| Tenant isolation at object level | Prevent cross-tenant disclosure | Confidentiality scenario | ABAC + object-level checks |
| Egress control and short-lived credentials | Control ERP push; scoped, auditable outbound | Exfiltration paths (ERP, export) | Per-tenant scoping, egress logs |

### Layer 3 — Host, Application, and Endpoint Controls

| Control | Purpose | Threat addressed | Evidence expected |
|---|---|---|---|
| Validation chain ordering (schema → signature → replay → authorization) | Cheap checks first; no state corruption before verification | All stages of both scenarios | Component diagram pipeline |
| ABAC authorization engine | Licence category, validity, station, customer evaluated together | Broken object-level authorization | Policy module, authorisation decisions audited |
| Hardware-backed device identity, short-lived certificates | Non-exportable keys; automated rotation; lifecycle revocation | Scenario 2 credential access and persistence | Certificate inventory, revocation policy |
| Host-level file integrity monitoring on edge nodes | Detect credential-store tampering | Scenario 2 credential access | FIM alerts on edge node |
| Tamper-evident enclosures, short screen locks with biometric unlock | Raise cost of physical device access | Scenario 2 initial access | Physical security procedure |
| SAST/DAST, container scanning, runtime protection | Reduce software defects across the platform | General application risk | CI/CD scan policy |

### Layer 4 — Operational, Managerial, and Monitoring Controls

| Control | Purpose | Threat addressed | Evidence expected |
|---|---|---|---|
| SIEM correlation and alerting | Turn the otherwise-silent stages into alertable events | Persistence stages of both scenarios | Alert rules, near-real-time forwarding (flow row 14) |
| Behavioural baselining per supplier and per engineer | Detect distribution shifts, impossible travel, out-of-roster certifications | Scenario 1 defense evasion, Scenario 2 impact | Baseline + anomaly alerting |
| SOAR playbooks and incident runbooks | Standardise containment and response | Recovery from any detected stage | Runbooks, escalation path |
| Periodic access and certificate review | Reduce privilege creep; revoke stale credentials | Insider risk, credential persistence | Review cadence |
| Append-only, hash-chained audit pipeline | Tamper-evident evidence for investigation and DGCA audit | All scenarios | Audit pipeline, WORM evidence store |
| Tabletop exercises and security reviews | Validate controls and governance | Preparedness across all threats | Exercise reports |

### Control-to-Threat Traceability Matrix

| Threat scenario | Attack stage | Proposed control | Layer | Prevent / Detect / Respond | Residual risk |
|---|---|---|---|---|---|
| Scenario 1 — supplier | Reconnaissance | Normalised errors; rate-limited validation failures | Network/Application | Prevent | Low |
| Scenario 1 — supplier | Initial access | Per-organisation signing credential (non-repudiation); MFA against the compromised-account variant | Network/Application | Detect/Respond | High |
| Scenario 1 — supplier | Execution | Supplier-signed submissions; reconciliation quarantine | Data | Prevent/Detect | Low |
| Scenario 1 — supplier | Defense evasion | Per-supplier behavioural baselining | Operational | Detect | Medium |
| Scenario 1 — supplier | Persistence | Append-only hash-chained provenance | Data | Prevent/Detect | Low |
| Scenario 1 — supplier | Impact | Integrity metadata propagation; engineer prompt | Data/Application | Prevent | Low |
| Scenario 2 — edge node | Initial access | Tamper-evident enclosure; biometric locks; inactivity alerts | Endpoint | Prevent/Detect | Medium |
| Scenario 2 — edge node | Credential access | Hardware device identity; short-lived certs; FIM | Data/Endpoint | Prevent/Detect | Low |
| Scenario 2 — edge node | Defense evasion | Server clock authority; monotonic sequence | Network/Application | Prevent | Low |
| Scenario 2 — edge node | Execution | Engineer-bound HSM signature verified before seal | Data | Prevent | Low |
| Scenario 2 — edge node | Persistence | Lifecycle-triggered revocation | Operational | Prevent | Low |
| Scenario 2 — edge node | Impact | End-to-end signature verification; out-of-roster anomaly detection | Data/Operational | Prevent/Detect | Low |

Every control listed in Layers 1–4 maps to at least one attack stage above; none is
a standalone assertion.

---

# B.4 Analyse — Gap Analysis and CVSS Risk Quantification

## Current State

The current design records certifications as a status flag plus a username and
accepts supplier submissions on the strength of an authenticated session. Part
provenance is stored as mutable database rows; device credentials are long-lived
and stored in software; device-supplied timestamps are accepted as submitted; and
validation is per-message with no behavioural baseline. The result, demonstrated
by both Task 2 scenarios, is a platform that records assertions without proving
who made them.

## Proposed State

The proposed design adds identity-bound signing at the point of assertion: every
release-to-service certification is signed with an engineer-bound HSM key and
verified before the record is sealed; every supplier submission is signed with a
per-organisation credential and quarantined pending reconciliation; devices use
hardware-backed identity with short-lived certificates; provenance is append-only
and hash-chained; and timestamps, sequences and behaviour are independently
verified server-side.

## Gap Analysis

| ID | Finding (gap) | Current design | Proposed design | CVSS 3.1 vector | Base score |
|---|---|---|---|---|---|
| GAP-01 | Supplier submissions bound to session only | Session authentication; no per-organisation cryptographic binding | Supplier-signed submissions; per-organisation signing credential; mandatory MFA | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | **9.6 Critical** |
| GAP-02 | No reconciliation of certificate references to issuing authority | References accepted as submitted | Quarantine pending reconciliation against manufacturer / issuing authority data | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | **9.6 Critical** |
| GAP-03 | Provenance stored as mutable rows | Direct DB update of part history | Append-only hash-chained provenance; periodic chain verification | AV:N/AC:H/PR:L/UI:N/S:U/C:N/I:H/A:N | **7.7 High** |
| GAP-04 | Certification recorded as flag + username | No proof of authorship | Engineer-bound signature via HSM-backed key tied to licence identity; verified before seal | AV:N/AC:H/PR:L/UI:N/S:C/C:N/I:H/A:N | **8.7 High** |
| GAP-05 | Long-lived software device credentials | Device certs stored in software | Hardware-backed device identity; short-lived certificates with rotation | AV:L/AC:H/PR:N/UI:N/S:C/C:H/I:H/A:N | **7.5 High** |
| GAP-06 | Device-supplied timestamps trusted | Offline batches accepted as submitted | Server-side clock authority; monotonic sequence numbers; bounded skew rejection | AV:L/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:N | **8.3 High** |
| GAP-07 | No per-supplier / per-engineer behavioural baseline | Per-message validation only | Behavioural baselining with anomaly alerting | AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N | **4.3 Medium** |
| GAP-08 | Verbose validation errors | Error responses disclose schema shape | Normalised error responses; rate limiting | AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N | **4.3 Medium** |
| GAP-09 | No integrity metadata propagation to certification | Downstream trusts upstream blindly | Integrity metadata carried with record; engineer prompted on unverified provenance | AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N | **8.3 High** |
| GAP-10 | Line-station devices physically accessible | Unattended tablets in shared facilities | Tamper-evident enclosures; inactivity locks; physical access alerting | AV:P/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:N | **8.4 High** |

## CVSS Scoring for the Top Two Vulnerabilities

The two highest-severity findings are selected for full vector justification.

### Vulnerability 1 — Supplier submissions bound to session only (GAP-01), base score 9.6 Critical

| Metric | Value | Reason |
|---|---|---|
| AV | N | Exploitable over the internet through the supplier portal |
| AC | L | Credential stuffing or phishing is straightforward against a shared account credential |
| PR | L | Requires a valid supplier session (low privilege in CVSS terms) |
| UI | N | No user interaction beyond the attacker's own session |
| S | C | A falsified record changes the security scope — it flows downstream into certification and ERP trust domains |
| C | N | Reading the record causes little harm |
| I | H | Complete integrity loss: an unapproved part enters the airworthy pool |
| A | N | Availability is not the target of this weakness |

**Vector:** `AV:N/AC:L/PR:L/UI:N/S:C/C:N/I:H/A:N` — **9.6 Critical**.
Reasoning: network-explotiable with trivial complexity against the platform's
critical-integrity asset, with a scope change because downstream certification
logic trusts the submitted data unconditionally.

### Vulnerability 2 — Certification without proof of authorship (GAP-04), base score 8.7 High

| Metric | Value | Reason |
|---|---|---|
| AV | N | Reaches the records service through an approved inbound path (sync or portal) |
| AC | H | Requires access to an approved inbound path or to device credentials |
| PR | L | Attacker operates as an authenticated actor in the sync path |
| UI | N | No user interaction required |
| S | C | A forged release changes the scope — it is pushed to the customer ERP and retained as audit evidence |
| C | N | Reading a certification is low harm |
| I | H | A fabricated release-to-service is a complete integrity violation |
| A | N | Availability not the primary impact |

**Vector:** `AV:N/AC:H/PR:L/UI:N/S:C/C:N/I:H/A:N` — **8.7 High**.
Reasoning: the central weakness of the platform — a certification is recorded as a
status flag plus username with no cryptographic proof of authorship, so the
validation chain cannot distinguish an authentic release from a fabricated one.

The remaining eight findings (GAP-03, GAP-05, GAP-06, GAP-07, GAP-08, GAP-09,
GAP-10) are scored in `risk/cvss-table.md` and `risk/risk-register.csv`.

## Risk Register

See `risk/risk-register.md` and `risk/risk-register.csv` for the full register with
likelihood / impact ratings, risk scores, owners and treatment plans. Summary:

| ID | Finding | Likelihood | Impact | Risk score | Treatment |
|---|---|---|---|---|---|
| GAP-01 | Supplier session-only binding | High | Severe | **Extreme** | Supplier-signed submissions + MFA (design) |
| GAP-02 | No certificate reconciliation | High | Severe | **Extreme** | Quarantine + reconciliation (design) |
| GAP-04 | Certification without proof of authorship | Medium | Severe | **High** | Engineer-bound HSM signature (design) |
| GAP-05 | Long-lived software device credentials | High | High | **High** | Hardware identity + short-lived certs (design) |
| GAP-06 | Device timestamps trusted | Medium | High | **High** | Server clock authority (design) |
| GAP-03 | Mutable provenance | Medium | High | **High** | Hash-chained append-only history (design) |
| GAP-09 | No integrity metadata propagation | Medium | High | **High** | Carry integrity metadata (design) |
| GAP-10 | Physical device access | Medium | High | **High** | Tamper controls + physical alerting (procedural + design) |
| GAP-07 | No behavioural baseline | Medium | Moderate | **Medium** | Baseline + anomaly alerting (design) |
| GAP-08 | Verbose errors | Medium | Low | **Medium** | Normalise errors (design) |

## Leadership Interpretation

**One-page executive risk memo.**

*To the Accountable Manager:* Two risks threaten this organisation's right to
operate, and both are integrity failures, not disclosure failures.

1. **Supplier records can be silently falsified (GAP-01, GAP-02 — 9.6 Critical).**
   A compromised supplier account can submit certification records that survive
   routine inspection. Four of six attack stages leave no detectable signal today.
   The consequence is physical: an unairworthy component enters service with
   paperwork asserting otherwise. Investment in supplier-signed submissions and
   certificate reconciliation directly reduces this to residual medium risk.
2. **Release-to-service records can be forged without proof of authorship
   (GAP-04 — 8.7 High).** A release is recorded as a status flag plus a username.
   An insider at a line station can certify work that never happened. Binding
   certification to the engineer's licence through an HSM-held signing key closes
   this.

Both are symptoms of one root cause: the platform records assertions without
proving who made them. The recommended investment — identity-bound signing — is the
highest-risk-reduction change available, is achievable incrementally in
monitor-only mode, and enables the non-repudiation and audit evidence that DGCA
inspection relies on. The current design is operationally functional but
regulatorily exposed; the proposed design trades moderate implementation cost for
existential-risk reduction.

---

# B.5 Reflect — Enterprise Constraints and Lifecycle Maintenance

## Technical Constraints

| Constraint | Explanation | Impact |
|---|---|---|
| Offline operation is mandatory | Hangar connectivity is unreliable and work cannot pause; devices must buffer and sync later | Forces acceptance of device-supplied timestamps today — the enabler of Scenario 2 |
| Legacy supplier integration | Small suppliers have weak internal controls and may lack modern client tooling | Supplier signing must be phased with portal support and training |
| DGCA certification requirements | Changes affecting flight or maintenance records require rigorous approval | Signing rollout must not disrupt release-to-service workflow |
| HSM availability on the shop floor | Signing at the point of certification needs key custody on certifying devices | Hardware-bound engineer keys add device cost and lifecycle management |
| Records database as system of record | Migration from mutable rows to hash-chained history must be lossless | Append-only migration plan with verification job |
| Downtime windows | Aircraft cannot be grounded for platform changes | Phased, monitor-only deployment |

## Organizational Constraints

| Constraint | Explanation | Impact |
|---|---|---|
| Budget ownership | KMS, SIEM, edge hardware and HSM-backed devices require capex approval | Remediation is sequenced; R-1 first, R-2 second |
| Team skills | Signature verification, certificate lifecycle and monitoring are new capabilities | Training and tooling investment needed |
| Cross-tenant confidentiality | Competitor carriers share one platform; breach of trust loses accounts | Tenant isolation is a contractual requirement, not optional |
| Vendor dependency | Identity provider, KMS, SIEM and ERP integrations are third-party | Contractual security reviews and API governance |
| Policy resistance | Engineers may resist signing friction at the point of release | Usability design: sign once per certification, not per keystroke |

## Cost / TCO Considerations

| Item | Cost driver | TCO note |
|---|---|---|
| KMS + HSM-backed signing | Per-key and per-operation costs | Justified by the Critical-integrity rows of the matrix |
| HSM-bound engineer keys | Hardware per certifying device | Highest unit cost; only engineers (not all technicians) need them |
| Short-lived certificate automation | Renewal infrastructure | Offsets the operational cost of manual revocation |
| SIEM + behavioural baselining | Ingestion and storage of audit telemetry | Needed to turn invisible stages into alerts |
| Edge hardware hardening | Tamper-evident enclosures, FIM | Modest per-site cost, high residual-risk reduction |
| Ongoing operations headcount | Monitoring, certificate ops, reviews | Growth offsets manual certificate and access review effort |

## Developer Experience Impact

| Change | Impact on developers |
|---|---|
| Signing in the validation chain | New verification path in the records service; monitor-only mode first |
| Supplier signing client | Portal and SDK change for suppliers; external developers affected |
| Certificate rotation automation | Reduces manual ops; standard tooling for renewals |
| CI/CD scanning (SAST/DAST, container scanning) | Adds scan overhead and approval gates to pipelines |
| Behavioural baseline + alerting | New data pipeline for anomaly detection |
| Error normalisation | Retrofits error handling across the portal |

## Deployment Sequencing

1. **Week 1:** Define signing format, identity model and per-entity key profiles.
2. **Week 2:** Implement signature verification in the records service in
   **monitor-only mode** — log invalid signatures without rejecting.
3. **Week 3:** Add alerting for unsigned or invalid certifications and submissions.
4. **Week 4:** Enforce rejection of invalid submissions for a pilot supplier
   cohort and pilot station.
5. **Later:** Expand to all suppliers and stations; add append-only hash-chained
   provenance migration; enable lifecycle-triggered certificate revocation;
   deploy behavioural baselining and physical tamper controls.

## Trade-off Analysis

The central engineering trade-off in this remediation is **verifiability versus
operational friction.** Every control that strengthens the integrity story — HSM
keys on certifying devices, supplier signing, server-side clock authority,
monitor-then-enforce rollout — adds latency, cost and process to the shop floor,
where maintenance work cannot pause. The trade-off is resolved in favour of
verifiability because the failure it prevents is existential (loss of DGCA
approval), not merely costly. A second trade-off is **speed versus safety of
rollout**: enforcement is deferred to a pilot cohort so that a misconfigured
signing path grounds records for one station rather than a fleet. A third is
**hardware spend versus residual risk**: HSM-bound engineer keys are the most
expensive item (only engineers, not technicians, need them) but they are the one
control that makes a forged certification cryptographically impossible rather than
merely detectable.

## Immediate High-Impact Remediation

**Recommended next-sprint change:** implement **identity-bound signing of every
certification and provenance-relevant submission**, verified at the records
service before a record is sealed.

| Criterion | Assessment |
|---|---|
| Risk reduction | Very high — directly addresses the convergence identified in Task 2 (both scenarios record assertions without proving who made them) |
| Implementation effort | Medium — verifiable in the existing validation chain; engineer signing at the certifying device; supplier signing at the portal |
| Business disruption | Low to medium — monitor-only rollout first, then enforce per cohort |
| Security value | High — establishes the trustworthy-records foundation that DGCA approval depends on |
| Long-term benefit | Enables non-repudiation, integrity metadata propagation, and stronger audit evidence |

**Why this is the highest-impact choice:** it interrupts both attack chains at
their earliest irreversible point. Once a record must carry a signature the
attacker cannot forge (non-exportable keys, hardware custody, identity-bound), the
Execution stage of both scenarios fails outright, and the Persistence stages no
longer compound. Every other finding is either subordinate to this (integrity
metadata propagation, reconciliation) or addressed in support of it (credential
lifecycle, monitoring). The remediation is proportional to the classification
matrix: the Critical-integrity rows receive cryptographic signing, while the
High-confidentiality row receives tenant isolation and access control.

**Supporting remediation (R-2):** physical and monitoring controls at line
stations — tamper-evident enclosures, enforced short screen locks with biometric
unlock, inactivity and enclosure-open alerting, and host-level file integrity
monitoring on the credential store. These convert the silent initial-access and
credential-access stages of Scenario 2 into detectable events.

---

## References and Assumptions

### Assumptions

1. Each line station operates exactly one hardened edge sync node; the edge
   node → API gateway crossing is a single, well-defined trust boundary.
2. Site WAN links are unreliable and maintenance work cannot pause, forcing
   offline operation and device-supplied timestamps.
3. Supplier submissions arrive as structured records, enabling validation,
   quarantine and reconciliation.
4. The records service is the only writer to the database; the repository is a
   chokepoint.
5. All signing keys are held in a KMS-backed HSM and are non-exportable.
6. Roles are coarse; ABAC is required for certification decisions.

### Regulatory verification required

- DGCA CAR 145 record-keeping requirements and retention periods (CAR 145.A.45 /
  A.55 references are plausible but should be confirmed against current CAR 145).
- DPDP Act obligations as applied to engineer personal and licence data.
- CVSS 3.1 vectors are derived for a simulated design from the classification
  matrix and Task 2 scenarios; they are justifiable but are not vendor-advisory
  scores.

### References

- BITS Pilani, *Advanced Cyber Security — Comprehensive Situated Learning
  Assignment Handbook* (SS\*ZG681 / SE\*ZG681), Section B templates.
- MITRE ATT&CK framework — tactic and technique naming conventions.
- DGCA, *Civil Aviation Requirements* CAR 145 (Approved Maintenance Organisations).
- FIRST, *CVSS Specification v3.1* — metric definitions and scoring.
- Simon Brown, *The C4 Model for Visualising Software Architecture*.
- PlantUML / C4-PlantUML standard library documentation.
