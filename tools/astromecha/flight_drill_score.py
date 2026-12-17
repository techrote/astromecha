#!/usr/bin/env python3
"""Score recorded ASTROMECHA moving-reference drill receipts (no game control)."""
import argparse
import json
import math
from pathlib import Path

TOL = 0.125
PREFIX = "PILOT_DRILL "
ACTIONS = ("world_brake", "match_beacon")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate receipt key")
        obj[key] = value
    return obj


def field_check(row):
    if type(row) is not dict or row.get("action") not in ACTIONS:
        raise ValueError("unexpected action in reference comparison")
    for k in ("world_speed_m_s", "relative_speed_m_s", "beacon_speed_m_s",
              "range_m", "closing_m_s", "lateral_m_s", "duration_s"):
        v = row.get(k)
        if not number(v) or (k != "closing_m_s" and v < 0):
            raise ValueError(f"invalid metric: {k}")
    if (row["range_m"] <= 0 or not 0.499 <= row["beacon_speed_m_s"] <= 3.001
            or type(row.get("shots")) is not int or row["shots"] < 0
            or not isinstance(row.get("reason"), str)):
        raise ValueError("invalid fixture bounds")
    if abs(math.hypot(row["closing_m_s"], row["lateral_m_s"]) - row["relative_speed_m_s"]) > 0.002:
        raise ValueError("closing/lateral speeds disagree with relative speed")
    if abs(row["world_speed_m_s"]-row["beacon_speed_m_s"]) > row["relative_speed_m_s"] + 0.002:
        raise ValueError("inconsistent world and relative speeds")


def receipts(lines):
    pending = None
    results = []
    for line in lines:
        if not line.startswith(PREFIX):
            continue
        which, _, value = line[len(PREFIX):].partition(" ")
        row = json.loads(value, object_pairs_hook=unique_pairs)
        if which == "start":
            field_check(row)
            if pending is not None:
                raise ValueError("overlapping receipts")
            pending = row
        elif which == "outcome":
            if type(row) is not dict or set(row) != {"begin", "end"} or row["begin"] != pending or pending is None:
                raise ValueError("unpaired or changed start receipt")
            end = row["end"]
            field_check(end)
            if end["action"] != pending["action"] or (end["duration_s"] < pending["duration_s"]
                    or abs(end["beacon_speed_m_s"] - pending["beacon_speed_m_s"]) > 0.01):
                raise ValueError("action, clock or beacon mismatch")
            results.append((pending, end))
            pending = None
        else:
            raise ValueError(f"unrecognized drill record: {which}")
    if pending is not None:
        raise ValueError("incomplete maneuver")
    return results


def score(rows):
    for (start, stop), (restart, match) in zip(rows, rows[1:]):
        if (start["action"], restart["action"]) != ACTIONS:
            continue
        beacon = start["beacon_speed_m_s"]
        good = (
            start["relative_speed_m_s"] <= TOL
            and stop["reason"] == match["reason"] == "complete"
            and abs(restart["beacon_speed_m_s"]-beacon) <= 0.01
            and start["shots"] == stop["shots"] == restart["shots"] == match["shots"]
            and stop["world_speed_m_s"] <= TOL
            and abs(stop["relative_speed_m_s"] - beacon) <= TOL
            and restart["relative_speed_m_s"] > 2*TOL
            and match["relative_speed_m_s"] <= TOL
            and abs(match["world_speed_m_s"]-beacon) <= TOL
        )
        if good:
            return {"verdict":"pass", "beacon_m_s":beacon,
                    "braked_world_m_s":stop["world_speed_m_s"],
                    "braked_relative_m_s":stop["relative_speed_m_s"],
                    "matched_world_m_s":match["world_speed_m_s"],
                    "matched_relative_m_s":match["relative_speed_m_s"],
                    "brake_s":stop["duration_s"],"match_s":match["duration_s"]}
    return {"verdict":"not demonstrated", "finished_maneuvers":len(rows)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    a = p.parse_args()
    try:
        with a.log.open(encoding="utf-8-sig", errors="replace") as source:
            result = score(receipts(source))
    except (OSError, ValueError, RecursionError) as e:
        p.exit(2, f"REFUSED: {e}\n")
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
