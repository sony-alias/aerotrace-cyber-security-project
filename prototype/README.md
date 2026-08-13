# AeroTrace Prototype

A runnable simulation of the AeroTrace MRO records platform. It is the working
evidence behind the report: it plays the two threat scenarios from **B.3 Task 2**
against the current and proposed designs, prints the four-layer defence-in-depth
inventory and control-to-threat traceability from **B.3 Task 3**, and walks the
monitor-only → enforce rollout from **B.5**.

## What it models

- **The validation chain** (schema → signature → replay → authorization →
  reconciliation), as in the C4 component diagram.
- **Design profiles** that switch between the *current* design (session-only
  auth, mutable provenance, no proof of authorship) and the *proposed* design
  (identity-bound signing, hash-chained provenance, server clock authority,
  ABAC, certificate reconciliation).
- **The two attack scenarios:**
  1. Supplier submission compromise → provenance laundering.
  2. Edge node compromise → forged release-to-service certification.
- **The defence-in-depth control stack** from Task 3, with each control mapped
  to an attack stage (prevent / detect / respond).
- **Phased rollout** (B.5): the same forged submission is accepted but logged in
  monitor-only mode, then rejected once enforcement is switched on.

## Run it

```bash
cd prototype
python3 main.py
```

No third-party dependencies; pure Python standard library.

## What you should see

For both scenarios the attack **succeeds silently** against the current design
and is **blocked at the execution stage** by the proposed design:

```
Result: current design blocks 0/2 scenarios; proposed design blocks 2/2
```

plus the layer inventory, the 12-row traceability matrix, and the rollout
walkthrough.

## Tests

```bash
python3 -m unittest tests.py
```

12 tests: hash-chain tamper detection, validation-chain ordering (schema before
signature), both scenarios against both designs, the legitimate signed flow still
working, monitor/enforce rollout modes, and defence-layer completeness.

## Layout

```text
prototype/
  main.py                  Demo runner (scenarios, defence layers, rollout)
  tests.py                 Unit tests
  aerotrace/
    crypto.py              Keyring (per-identity keys) and provenance hash chain
    models.py              Actor, Operation, outcome dataclasses
    audit.py               Append-only audit log
    validation.py          Validation chain + design profiles
    services.py            Records service, portal/sync, provenance & certification
    deployment.py          Platform wiring and test harness helpers
    defense.py             Task 3 four-layer controls + traceability matrix
    scenarios.py           The two scenarios (current vs proposed) + rollout
```