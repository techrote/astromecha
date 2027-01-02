"""Clock-separated characterisation of Mission002's read-only observation.

This module does not infer physical impacts from reticles, encoded FPS from RAF,
or player comfort from motion statistics. Run after ordinary-input gameplay.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import statistics
from collections import Counter
from functools import reduce
from pathlib import Path


def stats(values):
    values = sorted(float(x) for x in values if x is not None and math.isfinite(float(x)))
    return ({"n": len(values), "min": values[0], "median": statistics.median(values),
             "p95": values[math.ceil(.95 * len(values)) - 1], "max": values[-1]}
            if values else {"n": 0})


def length(value):
    return math.sqrt(sum(float(x) ** 2 for x in value))


def subtract(a, b):
    return [x-y for x, y in zip(a, b)]


def quaternion_velocity(a, b, dt):
    """Shortest world-frame angular velocity, rad/s, sign-invariant quaternions."""
    if dt <= 0 or not a or not b:
        return None
    na, nb = length(a), length(b)
    if min(na, nb) < 1e-12:
        return None
    ax, ay, az, aw = [x/na for x in a]
    bx, by, bz, bw = [x/nb for x in b]
    q = [aw*bx-bw*ax-by*az+bz*ay,
         aw*by-bw*ay-bz*ax+bx*az,
         aw*bz-bw*az-bx*ay+by*ax,
         bw*aw+bx*ax+by*ay+bz*az]
    if q[3] < 0:
        q = [-x for x in q]
    sine = length(q[:3])
    if sine < 1e-12:
        return [0.0, 0.0, 0.0]
    angle = 2*math.atan2(sine, max(0.0, q[3]))
    return [x*angle/sine/dt for x in q[:3]]


def observed_clock_grid_ms(values_us):
    """Observed timestamp grid, not a claim about hardware timer resolution."""
    values=sorted(set(round(x) for x in values_us))
    if len(values)<20:
        return None
    return reduce(math.gcd,(b-a for a,b in zip(values,values[1:]))) / 1000


def clock_model(pairs):
    """Synchronous-call brackets, not an unmeasured page/video offset."""
    valid = [p for p in pairs if p["engine_after_us"] >= p["engine_before_us"]]
    if not valid:
        return {"pairs": 0}
    lo = [p["browser_ms"]-p["engine_after_us"]/1000 for p in valid]
    hi = [p["browser_ms"]-p["engine_before_us"]/1000 for p in valid]
    mids = [(a+b)/2 for a, b in zip(lo, hi)]
    widths = [b-a for a, b in zip(lo, hi)]
    # A constant-offset intersection is conservative only while both monotonic
    # clocks have negligible relative drift over this run. Report failure.
    low, high = max(lo), min(hi)
    engine_grid=observed_clock_grid_ms([p[k] for p in valid for k in ("engine_before_us","engine_after_us")])
    browser_grid=observed_clock_grid_ms([p["browser_ms"]*1000 for p in valid])
    quantization_allowance=(engine_grid or 0)+(browser_grid or 0)
    return {"pairs": len(valid), "offset_browser_minus_engine_ms": statistics.median(mids),
            "unadjusted_offset_intersection_ms": [low, high] if low <= high else None,
            "constant_offset_intersection_ms": [low-quantization_allowance, high+quantization_allowance]
                if low-quantization_allowance <= high+quantization_allowance else None,
            "observed_engine_timestamp_grid_ms":engine_grid,"observed_browser_timestamp_grid_ms":browser_grid,
            "timestamp_grid_allowance_ms":quantization_allowance,
            "call_bracket_width_ms": stats(widths), "offset_midpoint_ms": stats(mids),
            "first_to_last_offset_change_ms": mids[-1]-mids[0],
            "valid_engine_range_us": [valid[0]["engine_before_us"], valid[-1]["engine_after_us"]],
            "interpretation": "Synchronous call brackets expanded by one observed timestamp-grid step for each clock. Grid is inferred from records, not certified timer resolution. Zero-width raw overlap is not exact synchronization; no display or video PTS claim."}


def cadence(rows, clock, scale=1.0, identity=None):
    times = [r[clock]*scale for r in rows if r.get(clock) is not None]
    intervals = [b-a for a, b in zip(times, times[1:]) if b>a]
    result = {"samples": len(times), "duration_s": (times[-1]-times[0]) if len(times)>1 else 0,
              "positive_interval_ms": stats(x*1000 for x in intervals),
              "nonpositive_intervals": sum(b<=a for a, b in zip(times, times[1:]))}
    if result["duration_s"] > 0:
        result["achieved_hz_over_span"] = (len(times)-1)/result["duration_s"]
    if identity:
        ids = [r[identity] for r in rows if r.get(identity) is not None]
        result["identity_repeats"] = sum(b==a for a, b in zip(ids, ids[1:]))
        result["identity_gap_count_including_pause"] = sum(max(0,b-a-1) for a, b in zip(ids, ids[1:]))
    return result


def angular_series(rows, quaternion_key, clock="engine_us", scale=1e-6):
    result, previous = [], None
    for a, b in zip(rows, rows[1:]):
        dt = (b[clock]-a[clock])*scale
        if a.get("generation") != b.get("generation") or dt<=0:
            previous = None
            continue
        velocity = quaternion_velocity(a.get(quaternion_key), b.get(quaternion_key), dt)
        if velocity is None:
            continue
        time = (a[clock]+b[clock])*scale*.5
        row = {"t":time,"speed_deg_s":math.degrees(length(velocity)),"velocity_rad_s":velocity,
               "acceleration_deg_s2":None,"tick":b.get("tick"),"paused":b.get("paused",False)}
        if previous and time>previous["t"]:
            row["acceleration_deg_s2"] = math.degrees(length(subtract(velocity,previous["velocity_rad_s"]))/(time-previous["t"]))
        result.append(row)
        previous=row
    return result


def engine_input_latency(renders, inputs, min_tick=None):
    """Bracket input-to-changed-engine-render reticle, without pixel claims."""
    all_motion = [e for e in inputs if e.get("class")=="InputEventMouseMotion" and length(e.get("relative",[0,0]))>0]
    motion = [e for e in all_motion if (min_tick is None or e.get("tick",min_tick)>=min_tick)
              and e.get("mouse_captured",True) and e.get("input_armed",True) and not e.get("menu",False)]
    times = [e["engine_us"] for e in motion]
    events = []
    pending = []
    index = bisect.bisect_right(times,renders[0]["engine_us"]) if renders else 0
    ignored_orbit = 0
    for a,b in zip(renders,renders[1:]):
        right=bisect.bisect_right(times,b["engine_us"])
        pending.extend(motion[index:right])
        index=right
        if a.get("camera_freelook") or b.get("camera_freelook"):
            ignored_orbit+=len(pending)
            pending=[]
            continue
        first=a.get("reticle_screen") or a.get("aim_screen")
        second=b.get("reticle_screen") or b.get("aim_screen")
        if not first or not second:
            continue
        delta = length(subtract(first,second))
        if delta < .01:
            continue
        candidates=pending
        if not candidates:
            continue
        events.append({"render_frame":b.get("render_frame"),"reticle_change_px":delta,
                       "coalesced_motion_events":len(candidates),
                       "observed_state":"HUD reticle" if b.get("reticle_screen") else "latest physical tool request (legacy)",
                       "first_event_to_render_ms":(b["engine_us"]-candidates[0]["engine_us"])/1000,
                       "last_event_to_render_ms":(b["engine_us"]-candidates[-1]["engine_us"])/1000,
                       "observation_interval_ms":(b["engine_us"]-a["engine_us"])/1000})
        pending=[]
    return {"intervals":len(events),"first_event_to_render_ms":stats(e["first_event_to_render_ms"] for e in events),
            "last_event_to_render_ms":stats(e["last_event_to_render_ms"] for e in events),
            "render_observation_interval_ms":stats(e["observation_interval_ms"] for e in events),
            "coalesced_event_counts":stats(e["coalesced_motion_events"] for e in events),
            "unresolved_motion_events":len(pending),"ignored_orbit_motion_events":ignored_orbit,
            "excluded_initial_or_unadmitted_motion_events":len(all_motion)-len(motion),
            "interpretation":"Pending engine motion burst to next changed post-draw aim state; saturation or anchor changes can confound individual event attribution. Not photon or encoded-video latency.",
            "events":events}


def extract(run):
    batches = run.get("instrumented_batches") or []
    return {key:[row for batch in batches for row in batch["payload"].get(key,[])]
            for key in ("samples","renders","shots","collisions","inputs","clock_pairs")}


def analyse(run):
    streams=extract(run)
    physics,renders,shots=streams["samples"],streams["renders"],streams["shots"]
    batches=run.get("instrumented_batches") or []
    camera_rates=angular_series(renders,"camera_quaternion")
    hull_rates=angular_series(physics,"hull_quaternion",clock="simulation_s",scale=1)
    report={"schema":2,"source":run.get("source"),"scenario":run.get("scenario"),"script_status":run.get("status"),
            "streams":{k:len(v) for k,v in streams.items()},
            "physics_wall_cadence":cadence(physics,"engine_us",1e-6,"tick"),
            "physics_simulation_cadence":cadence(physics,"simulation_s",1,"tick"),
            "render_cadence":cadence(renders,"engine_us",1e-6,"render_frame"),
            "clock_calibration":clock_model(streams["clock_pairs"]),
            "physics_sample_cost_us":stats(s.get("observer_sample_us") for s in physics),
            "render_sample_cost_us":stats(s.get("observer_sample_us") for s in renders),
            "batch_encode_cost_us":stats(b["payload"].get("previous_transfer",{}).get("encode_us") for b in batches),
            "batch_bridge_cost_us":stats(b["payload"].get("previous_transfer",{}).get("bridge_us") for b in batches),
            "batch_browser_parse_cost_ms":stats(b.get("parsed_ms",b["browser_ms"])-b["browser_ms"] for b in batches),
            "camera_speed_deg_s_wall":stats(x["speed_deg_s"] for x in camera_rates),
            "camera_acceleration_deg_s2_wall":stats(x["acceleration_deg_s2"] for x in camera_rates),
            "hull_speed_deg_s_simulation":stats(x["speed_deg_s"] for x in hull_rates),
            "observer_drops":batches[-1]["payload"].get("drops",{}) if batches else {},
            "browser_drops":run.get("highrate_browser_drops",run.get("instrumented_browser_drops")),
            "engine_input_to_render":engine_input_latency(renders,streams["inputs"],(run.get("initial_state") or {}).get("physics_tick")),
            "collision_signals":dict(Counter(s.get("kind") for s in streams["collisions"])),
            "actual_shots":len(shots),"actual_shot_hits":sum(bool(s.get("hit")) for s in shots),
            "out_of_arc_shots":sum(bool(s.get("aim_limited")) for s in shots),
            "automation_samples":sum(bool(s.get("automation_enabled")) for s in physics),
            "limitations":["Physics phase is a post-command scene callback, not atomic solver-state completion.",
                "Physics wall cadence falls when renderer runs slowly; configured60Hz is not achieved real time.",
                "Tick gap counts include deliberate pause/menu and generation transitions; drop counters are authoritative buffer loss.",
                "Final partial batch after last completed transfer is not represented in the browser archive.",
                "Engine frame_post_draw, browserRAF and videoPTS are independent; marker evidence required for PTS mapping.",
                "Input latency here observes reticle state after engine rendering; physical display latency unmeasured.",
                "Zero microsecond sample cost can mean below the observed clock grid, not zero instrumentation overhead.",
                "Collision signals report body entry/exit; no per-contact solver impulse receipts.",
                "Same-collider geometry does not establish visibility, comfort or per-shot acquisition success."]}
    hits=[]
    for s in shots:
        if s.get("hit") and s.get("completed_impact_projected") and s.get("aim_screen"):
            hits.append(length(subtract(s["aim_screen"],s["completed_impact_projected"])))
    report["actual_shot_cursor_to_projected_physical_hit_px"]=stats(hits)
    report["actual_shot_unprojected_hits"]=sum(s.get("hit") and s.get("completed_impact_projected") is None for s in shots)
    geometry=[]
    classes=Counter()
    for s in physics:
        if s.get("aim_limited"): classification="limited"
        elif not s.get("view_hit_id"): classification="no_view_hit"
        elif not s.get("physical_hit_id"): classification="no_physical_hit"
        elif s.get("view_hit_id")!=s.get("physical_hit_id"): classification="different_collider"
        elif s.get("projected_impact") is None: classification="behind_camera"
        else:
            classification="same_collider"
            geometry.append(length(subtract(s["aim_screen"],s["projected_impact"])))
        classes[classification]+=1
    report["aim_sample_classes"]=dict(classes)
    report["same_collider_predicted_intersection_error_px"]=stats(geometry)
    locked=[s for s in renders if (s.get("camera_experimental") or {}).get("lock_state")=="locked"]
    report["locked_render_samples"]=len(locked)
    report["locked_error_deg"]=stats(math.degrees((s["camera_experimental"]).get("lock_angle_error_rad",0)) for s in locked)
    report["lock_states"]=dict(Counter((s.get("camera_experimental") or {}).get("lock_state","reference") for s in renders))
    report["tether_displacement_m"]=stats(length((s.get("camera_experimental") or {}).get("tether_displacement",[0,0,0])) for s in renders)
    report["framing_from_center_fraction"]=stats(length([(s["hull_projected"][i]-s["viewport"][i]/2)/s["viewport"][i] for i in (0,1)])
            for s in renders if s.get("hull_projected") and s.get("viewport"))
    report["hull_behind_camera_render_samples"]=sum(s.get("hull_projected") is None for s in renders)
    report["obstructed_render_samples"]=sum(s.get("camera_blocked",False) for s in renders)
    report["alignment_error_deg"]=stats(math.degrees(s["alignment"]["error_rad"]) for s in physics
            if s.get("alignment") and s["alignment"].get("active") and s["alignment"].get("error_rad") is not None)
    return report,streams,camera_rates,hull_rates


def plots(output,streams,camera_rates,hull_rates):
    if not streams["samples"]:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    physics,renders=streams["samples"],streams["renders"]
    origin=physics[0]["engine_us"]/1e6
    x=lambda r:r["engine_us"]/1e6-origin
    fig,axes=plt.subplots(5,1,figsize=(12,13),layout="constrained")
    axes[0].plot([r["t"]-origin for r in camera_rates],[r["speed_deg_s"] for r in camera_rates],label="camera (render wall clock)")
    axes[0].plot([x(r) for r in physics],[math.degrees(length(r["angular_velocity"])) for r in physics],label="physical hull angular velocity")
    axes[0].set_ylabel("Angular speed °/s");axes[0].legend(fontsize=8)
    axes[1].plot([r["t"]-origin for r in camera_rates],[r["acceleration_deg_s2"] for r in camera_rates],label="camera angular acceleration")
    axes[1].set_ylabel("°/s²")
    for key,label in (("lock_angle_error_rad","lock error"),):
        rows=[r for r in renders if (r.get("camera_experimental") or {}).get(key) is not None]
        axes[2].plot([x(r) for r in rows],[math.degrees(r["camera_experimental"][key]) for r in rows],label=label)
    aligned=[r for r in physics if (r.get("alignment") or {}).get("active") and r["alignment"].get("error_rad") is not None]
    axes[2].plot([x(r) for r in aligned],[math.degrees(r["alignment"]["error_rad"]) for r in aligned],label="hull alignment error")
    axes[2].set_ylabel("Angular error °");axes[2].legend(fontsize=8)
    rows=[r for r in renders if r.get("camera_experimental")]
    axes[3].plot([x(r) for r in rows],[length(r["camera_experimental"].get("tether_displacement",[0,0,0])) for r in rows],label="tether displacement")
    axes[3].set_ylabel("Tether m");axes[3].legend(fontsize=8)
    axes[4].plot([x(r) for r in physics],[length(r["velocity"]) for r in physics],label="ship")
    axes[4].plot([x(r) for r in rows],[length(r["camera_experimental"].get("actual_velocity",[0,0,0])) for r in rows],label="camera")
    axes[4].set_ylabel("Velocity m/s");axes[4].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=.25);ax.set_xlabel("Engine monotonic seconds from first physics sample")
        for shot in streams["shots"]:ax.axvline(x(shot),color="#d58743",alpha=.3,linewidth=.6)
        for contact in streams["collisions"]:ax.axvline(x(contact),color="#c63052",alpha=.55,linewidth=.8)
    fig.savefig(output/"highrate-diagnostics.png",dpi=140);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--no-plots",action="store_true")
    args=parser.parse_args()
    run=json.loads((args.directory/"run.json").read_text())
    report,streams,camera_rates,hull_rates=analyse(run)
    (args.directory/"highrate-summary.json").write_text(json.dumps(report,indent=2)+"\n")
    (args.directory/"highrate-shot-receipts.json").write_text(json.dumps(streams["shots"],indent=2)+"\n")
    if not args.no_plots:plots(args.directory,streams,camera_rates,hull_rates)
    compact={k:v for k,v in report.items() if k!="engine_input_to_render"}
    print(json.dumps(compact,indent=2))
    return 0 if not report["automation_samples"] and not report["out_of_arc_shots"] else 1


if __name__=="__main__":
    raise SystemExit(main())
