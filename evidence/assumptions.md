# Evidence and Assumptions

## System scope

AeroTrace is a **simulated** enterprise architecture constructed for academic
purposes. It is inspired by the airline / MRO industry but no proprietary
organisational information is used. All component names, data flows, risks and
controls are generalised.

## Design assumptions

| # | Assumption | Consequence for the analysis |
|---|---|---|
| 1 | Each line station operates exactly one hardened edge sync node | The edge node → API gateway crossing is a single, well-defined trust boundary and the platform's most security-critical flow |
| 2 | Site WAN links are unreliable; maintenance work cannot pause | Offline operation is mandatory, which forces acceptance of device-supplied timestamps — the enabler of Scenario 2's clock manipulation stage |
| 3 | Supplier submissions arrive as structured records, not scanned documents | Validation, quarantine and reconciliation are feasible; this is the enabler of Scenario 1 |
| 4 | Records service is the only writer to the database | An attacker who compromises a domain manager still cannot write arbitrary SQL; the repository is a chokepoint |
| 5 | All signing keys are held in a KMS-backed HSM and are non-exportable | The proposed remediation (engineer-bound signatures) is technically credible |
| 6 | Roles are coarse; ABAC is required for certification decisions | Licence category, validity, station and customer assignment are evaluated together |



