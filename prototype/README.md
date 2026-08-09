# AeroTrace Prototype

A runnable simulation of the AeroTrace MRO records platform used to demonstrate
the two threat scenarios from **B.3 Task 2** against the current and the proposed
designs.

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

## Run it

```bash
cd prototype
python3 main.py
```

No third-party dependencies; pure Python standard library.

## What you should see

For both scenarios the attack **succeeds silently** against the current design and
is **blocked at the execution stage** by the proposed design:

```
Result: current design blocks 0/2 scenarios; proposed design blocks 2/2
```

## Tests

```bash
python3 -m unittest tests.py
```

Covers the hash-chain tamper detection and the ordering of the validation chain
(schema before signature, so a malformed message never reaches crypto checks).

## Layout

```text
prototype/
  main.py                  Demo runner
  tests.py                 Unit tests
  aerotrace/
    crypto.py              Keyring (HMAC-signed identities), hash chain
    models.py              Actor, Operation, outcomes
    audit.py               Append-only audit emitter
    validation.py          Validation chain + design profiles
    services.py            Records service, provenance & certification managers
    deployment.py          Platform wiring helpers
    scenarios.py           The two attack scenarios (current vs proposed)
```
