#!/usr/bin/env python3
from __future__ import annotations

from aerotrace.scenarios import run_all

HEADER = "=" * 74
SUB = "-" * 74


def main() -> None:
    print(HEADER)
    print("AeroTrace prototype - B.3 Task 2 threat scenarios")
    print("Current design vs proposed design (identity-bound signing)")
    print(HEADER)

    outcomes = run_all()

    for outcome in outcomes:
        print()
        print(f"Scenario {outcome.scenario}")
        print(SUB)
        status = "ATTACK SUCCEEDED" if outcome.succeeded else "ATTACK BLOCKED"
        print(f"  {outcome.design:16s} | {outcome.attack_stage:40s} | {status}")
        print(f"  detail: {outcome.detail}")
        if outcome.audit_events:
            print("  audit tail:")
            for event in outcome.audit_events:
                print(f"    {event}")

    print()
    print(HEADER)
    current = [o for o in outcomes if o.design == "current design"]
    proposed = [o for o in outcomes if o.design == "proposed design"]
    print(
        f"Result: current design blocks {sum(1 for o in current if not o.succeeded)}/{len(current)} "
        f"scenarios; proposed design blocks {sum(1 for o in proposed if not o.succeeded)}/{len(proposed)}"
    )
    print(HEADER)


if __name__ == "__main__":
    main()
