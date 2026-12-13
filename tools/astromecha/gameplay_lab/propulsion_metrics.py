"""Summarise ordinary-input ESDF observations. No synthetic physical results."""
import json
import math
import statistics
import sys
from pathlib import Path


def norm(v):
    return math.sqrt(sum(float(x)**2 for x in v))


def delta(a, b):
    return norm([float(x)-float(y) for x, y in zip(a, b)])


def analyse(run):
    points = {row["name"]: row["state"] for row in run.get("checkpoints", [])}
    out = {"source": run.get("source"), "scenario": run.get("scenario"),
           "status": run.get("status"), "clock_start": run.get("clock_start"),
           "clock_end": run.get("clock_end"), "checks": [], "measurements": {}}
    m = out["measurements"]
    checks = out["checks"]
    def check(name, predicate):
        checks.append({"case": name, "pass": bool(predicate)})
    def span(start, end):
        if start not in points or end not in points:
            return None
        a, b = points[start], points[end]
        dt = (b["physics_tick"]-a["physics_tick"])/60
        return {"simulation_s": dt, "displacement_m": delta(a["position"], b["position"]),
                "initial_speed_m_s": a["speed"], "final_speed_m_s": b["speed"],
                "velocity_change_m_s": delta(a["velocity"], b["velocity"]),
                "initial_angular_speed": a["angular_speed"], "final_angular_speed": b["angular_speed"]}
    for name, a, b in [
        ("coast", "coast-start", "coast-end"),
        ("reorientation", "retro-turn-start", "retro-ready"),
        ("deliberate_burn_including_tail", "retro-ready", "retro-tail"),
        ("spool_down_tail", "retro-cutoff", "retro-tail"),
        ("manual_release", "manual-release", "manual-coast"),
        ("acro_release", "acro-release", "acro-settled"),
        ("sideways_port", "sideways-start", "sideways-port"),
        ("sideways_starboard", "sideways-port", "sideways-starboard")]:
        value = span(a, b)
        if value is not None:
            m[name] = value
    if "coast" in m:
        check("physical coast retains velocity after spool tail", m["coast"]["velocity_change_m_s"] < .15)
    if "retro-ready" in points:
        m["retro_ready_angle_deg"] = math.degrees(points["retro-ready"]["propulsion_management"]["retrograde"]["error_rad"])
        check("measured retrograde acquisition angle", m["retro_ready_angle_deg"] <= 12.01)
    if "deliberate_burn_including_tail" in m:
        row = m["deliberate_burn_including_tail"]
        row["average_net_deceleration_m_s2"] = (row["initial_speed_m_s"]-row["final_speed_m_s"])/max(row["simulation_s"], 1e-9)
        check("main retrograde burn materially reduces velocity", row["final_speed_m_s"] < row["initial_speed_m_s"]*.4+.15)
        m["cutoff_reason"] = points["retro-tail"]["propulsion_management"]["inhibition"]
    for name in ("sideways-start", "sideways-port", "sideways-starboard"):
        if name in points:
            row = points[name]
            target = row.get("selected_target_position")
            if target:
                offset = [x-y for x,y in zip(target,row["position"])]
                heading = row["hull_forward"]
                cosine = sum(x*y for x,y in zip(offset, heading))/max(1e-9,norm(offset)*norm(heading))
                m[name+"_geometry"] = {"target_center_range_m": norm(offset),
                    "hull_target_angle_deg": math.degrees(math.acos(max(-1.,min(1.,cosine)))),
                    "aimed_range_m": row.get("target_range_m"), "closing_speed_m_s": row.get("target_closing_speed_m_s")}
    if run.get("scenario") == "esdf-stationkeeping":
        a, b, c = (points.get(k, {}) for k in ("station-tangential-coast", "sideways-port", "sideways-starboard"))
        if all("target_center_range_m" in r for r in (a,b,c)):
            m["station_separation_m"] = [r["target_center_range_m"] for r in (a,b,c)]
            m["station_tangential_speed_m_s"] = [r["target_relative_tangential_speed_m_s"] for r in (a,b,c)]
            check("lateral away thrust increases separation", b["target_center_range_m"] > a["target_center_range_m"] + .2)
            check("lateral toward thrust reduces separation", c["target_center_range_m"] < b["target_center_range_m"] - .2)
            check("drive-by retains tangential speed", c["target_relative_tangential_speed_m_s"] > .5)
            check("inward thrust reverses outward radial motion", b["target_relative_radial_speed_m_s"] < -.20 and c["target_relative_radial_speed_m_s"] > .20)
            start = points.get("sideways-start", {})
            check("planned transverse attitude is within five degrees", 85 <= float(start.get("target_hull_angle_deg", -1)) <= 95)
            controlled = points.get("station-inward-controlled", {})
            check("subsequent inward approach is controlled by opposite lateral thrust", abs(float(controlled.get("target_relative_radial_speed_m_s", 1000))) <= .30)
        else:
            check("measured asteroid-relative station-keeping checkpoints present", False)
    batches = run.get("instrumented_batches") or []
    rows = [r for batch in batches for r in batch.get("payload", batch).get("samples", [])]
    rows = [r for r in rows if r.get("propulsion_management", {}).get("preset") == "esdf"]
    m["highrate_physics_rows"] = len(rows)
    if rows:
        commanded = [abs(r["commanded_rcs_force"][2]) for r in rows if "commanded_rcs_force" in r]
        delivered = [abs(r["delivered_rcs_force"][2]) for r in rows if "delivered_rcs_force" in r]
        if commanded:
            m["axial_rcs_command_abs_max_n"] = max(commanded)
            check("no net longitudinal RCS target", max(commanded) < .1)
        if delivered:
            m["axial_rcs_actual_abs_max_n"] = max(delivered)
        m["physical_simulation_s_observed"] = sum(float(r.get("physics_delta_s",0)) for r in rows)
    if "combined-excavation" in points and "00-initial" in points:
        m["detached_cells_delta"] = points["combined-excavation"]["field"]["detached_cells"]-points["00-initial"]["field"]["detached_cells"]
        check("physical excavation changed represented material", m["detached_cells_delta"] > 0)
    for index, trial in enumerate(run.get("throttle_trials", [])):
        check("admitted throttle trial %d follows tap and physical-time semantics" % index, trial.get("pass", False))
    check("complete ordinary-input scenario", run.get("status") == "SCRIPT_COMPLETE")
    check("high-rate propulsion telemetry present", bool(rows))
    out["pass"] = all(c["pass"] for c in checks)
    return out


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    source = directory / "run.json"
    if not source.is_file():
        raise SystemExit("No ordinary-input observation archive")
    result = analyse(json.loads(source.read_text(encoding="utf-8")))
    (directory / "propulsion-metrics.json").write_text(json.dumps(result, indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["pass"] else 1)
