#!/usr/bin/env python3
"""Audit a visible ASTROMECHA Flight Director queue receipt log."""
import argparse
import json
import math
from pathlib import Path

PREFIX = "FLIGHT_QUEUE "
EXPECTED = ["match_body", "approach", "circle", "match_body"]


def unique(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("duplicate receipt key")
        values[key] = value
    return values


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def audit(lines):
    active = None
    assigned = set()
    completed = []
    previous_tick = -1
    previous_revision = -1
    stop = False
    stale = False
    for line in lines:
        if not line.startswith(PREFIX):
            continue
        record = json.loads(line[len(PREFIX):], object_pairs_hook=unique)
        tick, revision, leg = (record[k] for k in ("tick", "queue_revision", "leg_id"))
        if (not all(type(v) is int and v >= 0 for v in (tick, revision, leg))
                or tick < previous_tick or revision < previous_revision
                or (revision == previous_revision and record.get("event") != "refused")):
            raise ValueError("nonmonotonic event ledger")
        previous_tick, previous_revision = tick, revision
        event = record["event"]
        if event == "started":
            if active is not None or not leg or leg in assigned or record["reason"] != "explicit_continue":
                raise ValueError("overlapping, duplicate, or implicit start")
            active = record
            assigned.add(leg)
        elif event == "finished":
            if active is None or any(record[k] != active[k] for k in ("leg_id", "kind", "generation", "target_id")):
                raise ValueError("terminal result not bound to the active leg")
            if record.get("command_accepted") is not True or record.get("neutral_demand") is not True:
                raise ValueError("terminal result lacks accepted neutral demand")
            if record["reason"] == "complete":
                completed.append(record)
            elif record["reason"] in ("manual_stop", "safety_cut"):
                stop = True
            active = None
        elif event == "refused":
            if active is not None:
                raise ValueError("refusal superseded a running leg")
            stale |= record["reason"] == "stale reference lock"
        else:
            raise ValueError("unexpected receipt event")
    if active is not None:
        raise ValueError("incomplete receipt ledger")
    chain = completed[:4]
    same_reference = len(chain) == 4 and len({(r["generation"], r["target_id"]) for r in chain}) == 1
    matches = ([r["kind"] for r in chain] == EXPECTED and same_reference
               and all(finite(r.get("relative_m_s")) for r in chain)
               and chain[0]["target_id"] > 0 and chain[1]["relative_m_s"] <= 0.085
               and chain[3]["relative_m_s"] <= 0.125)
    result = {"four_leg_chain": matches, "manual_or_safety_cut": stop,
              "stale_reference_refused": stale, "completed_legs": len(completed)}
    if matches:
        result.update(approach_range_m=chain[1]["range_m"],
                      arc_exit_relative_m_s=chain[2]["relative_m_s"],
                      final_relative_m_s=chain[3]["relative_m_s"])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    a = p.parse_args()
    try:
        with a.log.open(encoding="utf-8-sig", errors="replace") as source:
            result = audit(source)
    except (OSError, ValueError, KeyError, TypeError) as error:
        p.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, allow_nan=False, sort_keys=True))
    return 0 if all(result[k] for k in ("four_leg_chain","manual_or_safety_cut","stale_reference_refused")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
