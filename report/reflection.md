# Reflection — AeroTrace Cyber Security Assignment

## What the exercise changed about how we think

The strongest shift was from describing a system to attacking it. The architecture
phase (B.1) is comfortable — listing containers, drawing flows, naming controls.
Threat modelling (B.3 Task 2) forces a different question: *"if I wanted to cause
the failure I described in Task 1, how would I actually do it, step by step, with
what I could realistically obtain?"* Answering that converts a checklist of
controls into a chain of stages, each of which is either a place the attack stops
or a place it doesn't. That is what made defence-in-depth concrete rather than a
buzzword: you do not have to stop the first step; you have to interrupt the chain.

## What was hardest

1. **Making scenarios specific to the architecture.** The guidance repeatedly
   warns that a scenario pasted from another system's report is a marked failure.
   The discipline was naming a component, a data flow row, and a boundary for every
   stage. The edge-node scenario only became honest once we conceded that stage 3
   (clock manipulation) works *because* of a design decision we had made for
   offline operation — the platform accepts timestamps from a device it does not
   fully control.
2. **Filling the detection column.** It is the column the assignment flags as
   under-filled, and it is the honest one. Most stages of both scenarios leave no
   usable signal in the current design; the intellectually honest answer was
   "none," not an invented log. Admitting that is what makes the gap analysis in
   B.4 and the remediation in B.5 follow naturally.
3. **Getting the CIA shapes right.** High criticality does not mean High
   everywhere. The release-to-service row (C: Low, I: Critical, A: High) looks
   strange until you articulate why — and that articulation is the justification
   for the whole cryptographic design.

## Convergence insight

The most valuable realisation was that the two scenarios are one vulnerability
written twice. Scenario 1 attacks trust in submitted data; Scenario 2 attacks trust
in the submitting actor. Both are possible because the platform records assertions
without proving who made them, and neither requires a software defect — both
operate through intended interfaces. Naming that single root cause made the
remediation ordering obvious: fix authorship, and both chains break at the same
point.

## Limits and next steps

- Regulatory figures (CAR 145 retention, DPDP Act obligations) are plausible but
  must be verified and cited before submission.
- The prototype (see `prototype/`) demonstrates the validation-chain logic and
  both attack chains in code, but is a simulation: it does not model HSM
  non-exportability, physical tamper, or WORM storage behaviour with real
  guarantees.
- A natural extension is running the two scenarios against the *proposed* design
  in the prototype to demonstrate that each stage is now interrupted.
