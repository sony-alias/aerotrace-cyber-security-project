#!/usr/bin/env python3
# AeroTrace prototype demo. prints the two Task 2 attack scenarios against the
# current and proposed designs, the Task 3 defence-in-depth control inventory
# with the control-to-threat traceability, and the B.5 monitor-only -> enforce
# rollout replayed against the same forged submission.

from aerotrace.defense import control_counts, layers_map, traceability_rows
from aerotrace.scenarios import run_all, run_rollout

HEADER = "=" * 74
DASH = "-" * 74


def _outcome_block(outcome):
    status = "ATTACK SUCCEEDED (vulnerability confirmed)" if outcome.succeeded else "ATTACK BLOCKED"
    print("  %-16s | %-38s | %s" % (outcome.design, outcome.attack_stage, status))
    print("    %s" % outcome.detail)
    if outcome.audit_events:
        print("    audit log tail:")
        for event in outcome.audit_events:
            print("      %s" % event)


def part_scenarios():
    print(HEADER)
    print("PART 1+2 - B.3 Task 2: multi-stage attack scenarios")
    print("both attacks are run against the current design and the proposed design")
    print(HEADER)

    for i, outcome in enumerate(run_all(), 1):
        if i % 2 == 1:
            print()
            print("Scenario %d: %s" % (1 + (i - 1) // 2, outcome.scenario))
            print(DASH)
        _outcome_block(outcome)


def part_defense():
    print()
    print(HEADER)
    print("PART 3 - B.3 Task 3: defence-in-depth control inventory")
    print("four layers, five controls each, every control tied to an attack stage")
    print(HEADER)

    for number, name, controls in layers_map():
        print("  Layer %d - %s (%d controls)" % (number, name, len(controls)))
        for text in controls:
            print("      * %s" % text)

    print()
    print("  control-to-threat traceability (%d mappings)" % len(traceability_rows()))
    print(DASH)
    for scenario, stage, control, layer, action, _ in traceability_rows():
        print("  %-18s %-16s -> %-60s [%s] %s" % (scenario, stage, control, layer, action))


def part_rollout():
    print()
    print(HEADER)
    print("PART 4 - B.5 deployment sequencing: monitor-only then enforce")
    print("the same forged supplier submission, replayed at two rollout points")
    print(HEADER)

    labels = {"monitor": "week 2 (monitor-only)", "enforce": "week 4 (enforced)"}
    for mode, result, audit in run_rollout():
        outcome = "ACCEPTED for continuity" if result.accepted else "REJECTED - %s" % result.reason
        print("  %s:  submission %s" % (labels[mode], outcome))
        for event in audit:
            print("      %s" % event)
        print()


def main():
    part_scenarios()
    part_defense()
    part_rollout()

    print(HEADER)
    outcomes = run_all()
    current = [o for o in outcomes if o.design == "current design"]
    proposed = [o for o in outcomes if o.design == "proposed design"]
    print(
        "Result: current design blocks %d/%d scenarios; proposed design blocks %d/%d"
        % (
            sum(1 for o in current if not o.succeeded),
            len(current),
            sum(1 for o in proposed if not o.succeeded),
            len(proposed),
        )
    )
    print("defense layers: %s" % control_counts())
    print(HEADER)


if __name__ == "__main__":
    main()