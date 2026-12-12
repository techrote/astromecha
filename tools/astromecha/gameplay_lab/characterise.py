"""Mission 002 analysis of recorded ordinary input, physical receipts and video.

Every unavailable measurement stays null. This tool does not control the game.
"""
import argparse
import json
import math
from pathlib import Path
import statistics

from metrics import distance, quaternion_angle, locked_motion


def stats(values):
    values = sorted(float(x) for x in values if x is not None and math.isfinite(float(x)))
    if not values:
        return {"n": 0}
    return {"n": len(values), "min": values[0], "median": statistics.median(values),
            "p95": values[math.ceil(.95 * len(values)) - 1], "max": values[-1]}


def norm(v):
    return math.sqrt(sum(float(x) ** 2 for x in v)) if v is not None else None


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def streams(run):
    batches = run.get("instrumented_batches") or []
    return {name: [item for batch in batches for item in batch["payload"].get(name, [])]
            for name in ("samples", "renders", "shots", "collisions", "inputs", "clock_pairs")}


def characterise(run):
    data = streams(run)
    samples, renders, shots = data["samples"], data["renders"], data["shots"]
    report = {"schema": 2, "source": run.get("source"), "scenario": run["scenario"],
              "browser": run.get("environment", {}).get("browser"), "status": run["status"],
              "script_error": run.get("error"), "recording": run.get("recording"),
              "instrumentation_requested": run.get("instrumentation_requested"),
              "binding_profile": run.get("binding_profile"),
              "read_only_observation": not any(s.get("automation_enabled") or s.get("aim_override_enabled") for s in samples),
              "counts": {name: len(items) for name, items in data.items()},
              "limitations": [
                  "Post-command physics, post-draw render, browser input arrival and encoded video are distinct clocks/phases.",
                  "Same-collider prediction correspondence is not a completed physical hit metric.",
                  "Camera-hull lock uses the interpolated render hull; raw physics-hull difference includes presentation timing.",
                  "Quaternion speed estimates are adjacent sampled shortest rotations; unresolved turns between samples remain possible.",
                  "Optical flow and visual angular acceleration are descriptive comfort proxies, not human comfort acceptance.",
                  "Requested identical tick intervals do not imply deterministic trajectories across variable browser/event pacing."]}
    events = (run.get("observation") or {}).get("events", [])
    motions = []
    for action in run.get("actions", []):
        if action["action"] != "move" or "end" not in action:
            continue
        actual = locked_motion(events, action["start"]["browser_ms"], action["end"]["browser_ms"])
        requested = action["args"]
        motions.append({"tick": action["tick"], "requested": requested, "actual": actual,
                        "error_px": distance(requested, actual), "locked": action.get("pointer_locked_before")})
    report["mouse_calibration"] = {"motions": motions, "error_px": stats(m["error_px"] for m in motions),
                                    "nonzero_error_count": sum(m["error_px"] > .5 for m in motions)}
    checkpoints = {c["name"]: c for c in run.get("checkpoints", [])}
    invariant_windows = []
    for mode in ("manual", "assisted", "precision"):
        before, after = checkpoints.get(mode + "-before"), checkpoints.get(mode + "-after")
        if not before or not after:
            continue
        selected = [s for s in samples if before["state"]["physics_tick"] <= s["tick"] <= after["state"]["physics_tick"]]
        a, b = before.get("instrumented"), after.get("instrumented")
        invariant_windows.append({"mode": mode, "samples": len(selected),
            "requested_rotation_magnitude": stats(norm(s["requested_rotation"]) for s in selected),
            "hull_orientation_change_deg": quaternion_angle(a["hull_quaternion"], b["hull_quaternion"]) if a and b else None,
            "camera_orientation_change_deg": quaternion_angle(a["camera_quaternion"], b["camera_quaternion"]) if a and b else None,
            "cursor_change": distance(before["state"]["aim_cursor"], after["state"]["aim_cursor"]),
            "alignment_active_samples": sum(bool((s.get("alignment") or {}).get("active")) for s in selected)})
    report["independent_mouse_windows"] = invariant_windows
    report["checkpoint_observations"] = [{"name": c["name"], "tick": c["state"]["physics_tick"],
        "alignment": c["state"].get("alignment"), "camera": c["state"].get("camera"),
        "armed": c["state"].get("armed"), "menu": c["state"].get("menu"), "settings": c["state"].get("settings")}
        for c in run.get("checkpoints", [])]
    classes = {k: 0 for k in ("limited", "no_view_hit", "no_physical_hit", "different_collider", "unprojectable", "same_collider")}
    prediction_errors = []
    for s in samples:
        if s.get("aim_limited"):
            key = "limited"
        elif not s.get("view_hit_id"):
            key = "no_view_hit"
        elif not s.get("physical_hit_id"):
            key = "no_physical_hit"
        elif s["physical_hit_id"] != s["view_hit_id"]:
            key = "different_collider"
        elif s.get("projected_impact") is None:
            key = "unprojectable"
        else:
            key = "same_collider"
            prediction_errors.append(distance(s["projected_impact"], s["aim_screen"]))
        classes[key] += 1
    actual_errors = [distance(s["completed_impact_projected"], s["aim_screen"]) for s in shots
                     if s.get("hit") and s.get("completed_impact_projected") is not None and s.get("aim_screen") is not None]
    report["aim"] = {"sample_classes": classes, "prediction_error_px_same_collider": stats(prediction_errors),
        "shot_receipts": len(shots), "physical_hit_receipts": sum(bool(s.get("hit")) for s in shots),
        "physical_hit_fraction_of_admitted_shots": sum(bool(s.get("hit")) for s in shots) / len(shots) if shots else None,
        "completed_hit_cursor_error_px": stats(actual_errors),
        "shot_error_basis": "Actual receipt impact_position projected synchronously in tool fired-signal callback; requires completed physical hit. No substitute from a reticle/predicted intersection.",
        "out_of_arc_fire_requested_samples": sum(s.get("fire_requested", False) and s.get("aim_limited", False) for s in samples),
        "inhibited_fire_samples": sum(s.get("fire_requested", False) and not s.get("fire_eligible", False) for s in samples),
        "limited_shot_receipts": sum(bool(s.get("aim_limited")) for s in shots)}
    cam_samples = [(s, s.get("camera_experimental")) for s in renders if s.get("camera_experimental")]
    locked = [(s, c) for s, c in cam_samples if c.get("lock_state") == "locked"]
    report["camera"] = {
        "lock_state_counts": {key: sum(c.get("lock_state") == key for _, c in cam_samples)
                              for key in ("free", "acquiring", "locked", "obstructed")},
        "locked_render_hull_quaternion_error_deg": stats(quaternion_angle(s["camera_quaternion"], s["render_hull_quaternion"]) for s, _ in locked),
        "locked_controller_error_deg": stats(math.degrees(c["lock_angle_error_rad"]) for _, c in locked),
        "separation_m": stats(c.get("separation") for _, c in cam_samples),
        "tether_displacement_m": stats(norm(c.get("tether_displacement")) for _, c in cam_samples),
        "spring_displacement_m": stats(norm(c.get("spring_displacement")) for _, c in cam_samples),
        "spring_relative_velocity_m_s": stats(norm(c.get("spring_relative_velocity")) for _, c in cam_samples),
        "blocked_frames": sum(bool(c.get("blocked")) for _, c in cam_samples),
        "path_blocked_frames": sum(bool(c.get("path_blocked")) for _, c in cam_samples),
        "clearance_failed_frames": sum(bool(c.get("clearance_failed")) for _, c in cam_samples),
        "ship_not_projectable_frames": sum(s.get("hull_projected") is None for s in renders),
        "screen_offset_px": stats(distance(s["hull_projected"], [s["viewport"][0]/2, s["viewport"][1]/2]) for s in renders if s.get("hull_projected") is not None),
        "screen_offset_fraction_height": stats(distance(s["hull_projected"], [s["viewport"][0]/2, s["viewport"][1]/2])/s["viewport"][1] for s in renders if s.get("hull_projected") is not None),
        "projected_bounds_available": any(s.get("projected_model_bounds") is not None or (s.get("camera_experimental") or {}).get("model_bounds") is not None for s in renders),
        "model_envelope_visible_fraction": stats((c.get("model_bounds") or {}).get("visible_envelope_fraction") for _,c in cam_samples),
        "model_envelope_near_clearance_m": stats((c.get("model_bounds") or {}).get("near_plane_clearance_m") for _,c in cam_samples),
        "model_envelope_cropped_frames": sum(not (c.get("model_bounds") or {}).get("within_viewport",True) for _,c in cam_samples),
        "model_bounds_basis": "Conservative transformed mesh rest-AABB with tool articulation envelope; approximate, not rendered silhouette and excludes exhaust."}
    rates, hull_rates, accelerations, times = [], [], [], []
    for a, b in zip(renders, renders[1:]):
        dt = (b["engine_us"] - a["engine_us"]) / 1e6
        if dt <= 0:
            continue
        rate = quaternion_angle(a["camera_quaternion"], b["camera_quaternion"]) / dt
        rates.append(rate)
        hull_rates.append(quaternion_angle(a["render_hull_quaternion"], b["render_hull_quaternion"]) / dt)
        times.append(b["simulation_s"])
        if len(rates) > 1:
            accelerations.append(abs(rates[-1] - rates[-2]) / dt)
    report["render_rotation"] = {"camera_deg_s": stats(rates), "hull_deg_s": stats(hull_rates),
        "camera_scalar_speed_change_deg_s2": stats(accelerations),
        "camera_sampled_path_deg": sum(quaternion_angle(a["camera_quaternion"], b["camera_quaternion"]) for a, b in zip(renders, renders[1:]))}
    for first, last in (("combined-fr-first", "combined-fr-stable"), ("unlock-before", "unlock-persist")):
        a, b = checkpoints.get(first), checkpoints.get(last)
        if a and b:
            lo, hi = a["state"]["physics_tick"], b["state"]["physics_tick"]
            rows = [s for s in samples if lo <= s["tick"] <= hi]
            report.setdefault("interaction_windows", {})[first + "_to_" + last] = {
                "samples": len(rows), "simulation_duration_s": (hi-lo)/60,
                "hull_angular_velocity_rad_s": stats(norm(s["angular_velocity"]) for s in rows),
                "requested_rotation_magnitude": stats(norm(s["requested_rotation"]) for s in rows),
                "hull_path_deg": sum(quaternion_angle(x["hull_quaternion"], y["hull_quaternion"]) for x, y in zip(rows, rows[1:])),
                "alignment_first": rows[0].get("alignment") if rows else None,
                "alignment_last": rows[-1].get("alignment") if rows else None}
    return report, data


def inspect_video(path, run, output):
    """Decode a bounded feature-flow sample and every visible marker frame."""
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"status": "DECODE_FAILED"}
    fps = cap.get(cv2.CAP_PROP_FPS)
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    sync_rows = run.get("highrate_browser_sync") or []
    sync_by_code = {row["code"]: row for row in sync_rows}
    decoded, flow, previous = [], [], None
    previous_s = 0.0
    total = 0
    stride = max(1, round(fps/5))
    marker_layout = sync_rows[0]["layout"] if sync_rows else None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        timestamp = cap.get(cv2.CAP_PROP_POS_MSEC)/1000
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if marker_layout:
            l = marker_layout
            left, top = width-l["right"]-l["width"], height-l["bottom"]-l["height"]
            brightness = []
            for bit in range(16):
                x = int(left+l["binary_x"]+bit*l["bit_pitch"]+l["bit_width"]/2)
                y = int(top+l["binary_y"]+l["bit_height"]/2)
                brightness.append(float(np.median(gray[y-2:y+3, x-2:x+3])))
            confident = all(v < 70 or v > 190 for v in brightness)
            code = sum(1 << i for i, v in enumerate(brightness) if v > 130)
            if confident and code in sync_by_code:
                decoded.append({"frame": total, "video_s": timestamp, "code": code,
                                "browser_ms": sync_by_code[code]["browser_ms"]})
        if total % stride == 0:
            if previous is not None:
                mask = np.zeros_like(gray)
                # HUD occupies edges; middle hull/reticle is excluded. This is
                # scene-rich sampled image motion, not semantic world tracking.
                mask[int(.16*height):int(.82*height), int(.20*width):int(.80*width)] = 255
                mask[int(.32*height):int(.74*height), int(.40*width):int(.60*width)] = 0
                points = cv2.goodFeaturesToTrack(previous, 220, .02, 8, mask=mask)
                row = {"video_s": timestamp, "interval_s": timestamp-previous_s,
                       "detected_features": 0 if points is None else len(points), "valid_features": 0}
                if points is not None and len(points) >= 8:
                    nxt, status, err = cv2.calcOpticalFlowPyrLK(previous, gray, points, None,
                        winSize=(21,21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,.01))
                    good = status.reshape(-1).astype(bool) & (err.reshape(-1) < 30)
                    p, q = points.reshape(-1,2)[good], nxt.reshape(-1,2)[good]
                    inside = (q[:,0]>=0)&(q[:,0]<width)&(q[:,1]>=0)&(q[:,1]<height)
                    p, q = p[inside], q[inside]
                    row["valid_features"] = len(p)
                    if len(p) >= 8 and timestamp > previous_s:
                        velocity = (q-p)/(timestamp-previous_s)
                        magnitude = np.linalg.norm(velocity, axis=1)
                        row.update(median_px_s=float(np.median(magnitude)), p95_px_s=float(np.percentile(magnitude,95)),
                            mean_vector_px_s=np.mean(velocity,axis=0).tolist(),
                            feature_count_sufficient=True)
                    else:
                        row["feature_count_sufficient"] = False
                else:
                    row["feature_count_sufficient"] = False
                flow.append(row)
            previous, previous_s = gray, timestamp
        total += 1
    cap.release()
    first_by_code = {}
    for row in decoded:
        first_by_code.setdefault(row["code"], row)
    offsets = [r["browser_ms"]/1000-r["video_s"] for r in first_by_code.values()]
    offset = statistics.median(offsets) if offsets else None
    residual = [v-offset for v in offsets] if offset is not None else []
    sync = {"status": "VALIDATED_VISIBLE_CODES" if len(offsets) >= 20 else "INSUFFICIENT_MARKER_DATA",
        "distinct_codes": len(offsets), "decoded_frames": len(decoded), "video_frames": total,
        "video_fps": fps, "browser_s_minus_video_s": offset, "first_code_residual_s": stats(residual),
        "conservative_observed_alignment_uncertainty_s": (max(abs(v) for v in residual)+.1+(1/fps if fps else .04)) if residual else None,
        "basis": "Median mapping from first encoded occurrence of decoded 16-bit 100ms DOM timecode to its retained browser timestamp.",
        "limitations": ["Visible DOM marker is not game frame scanout; render telemetry maps separately through bridge clock brackets.",
            "100ms marker quantization, video frame interval and observed residual retained; no frame-accurate claim.",
            "Repeated encoded frames and renderer stalls can widen synchronization uncertainty."],
        "decoded": list(first_by_code.values())}
    write(output/"sync-validation.json", sync)
    flow_report = {"status": "MEASURED" if any(r.get("feature_count_sufficient") for r in flow) else "INSUFFICIENT_FEATURES",
        "method": "Sparse pyramidal Lucas-Kanade, 5Hz image pairs, HUD/central hull/reticle masked, at least8 tracked features, photometric error<30.",
        "frame_size": [width,height], "sample_pairs": len(flow),
        "insufficient_feature_pairs": sum(not r.get("feature_count_sufficient") for r in flow),
        "median_motion_px_s": stats(r.get("median_px_s") for r in flow),
        "limitations": ["Mask is geometric, not semantic: asteroid movement and independent debris are not separable from camera motion.",
            "Quiet dark background can supply no valid features; deficient intervals are omitted from motion estimates.",
            "High rotation, occlusion and repeated textures can lose tracks; no precision estimate is inferred for those intervals."],
        "samples": flow}
    write(output/"optical-flow.json", flow_report)
    return {"sync": {k:v for k,v in sync.items() if k!="decoded"},
            "optical_flow": {k:v for k,v in flow_report.items() if k!="samples"}}


def plot(data, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    samples, renders = data["samples"], data["renders"]
    if not samples or not renders:
        return
    fig, axes = plt.subplots(5,1,figsize=(12,14),layout="constrained")
    t = [s["simulation_s"] for s in samples]
    rt = [s["simulation_s"] for s in renders]
    axes[0].plot(t,[norm(s["velocity"]) for s in samples],label="Craft speed m/s")
    axes[0].plot(t,[norm(s["angular_velocity"]) for s in samples],label="Hull angular speed rad/s")
    cam = [(s,s.get("camera_experimental")) for s in renders if s.get("camera_experimental")]
    axes[1].plot([s["simulation_s"] for s,c in cam],[norm(c["spring_displacement"]) for s,c in cam],label="Spring displacement m")
    axes[1].plot([s["simulation_s"] for s,c in cam],[norm(c["spring_relative_velocity"]) for s,c in cam],label="Spring relative speed m/s")
    axes[2].plot(rt,[distance(s["hull_projected"],[s["viewport"][0]/2,s["viewport"][1]/2]) if s.get("hull_projected") is not None else math.nan for s in renders],label="Hull centre offset px")
    axes[3].plot([s["simulation_s"] for s,c in cam],[math.degrees(c["lock_angle_error_rad"]) for s,c in cam],label="Lock target angle deg")
    axes[4].plot(t,[s["shots"] for s in samples],label="Completed shot count")
    axes[4].scatter([s["simulation_s"] for s in data["collisions"]],[0]*len(data["collisions"]),marker="x",label="Collision lifecycle receipt")
    for ax in axes:
        ax.set_xlabel("Measured simulation seconds (pauses excluded)")
        ax.grid(alpha=.3)
        ax.legend(loc="upper right")
    fig.savefig(output/"camera-characterisation.png")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("video", type=Path)
    args = parser.parse_args()
    if not (args.output/"run.json").exists():
        write(args.output/"characterisation-summary.json", {"status":"NO_RUN_JSON"})
        raise SystemExit(0)
    run = json.loads((args.output/"run.json").read_text())
    report, data = characterise(run)
    original = args.video/"gameplay.webm"
    if original.exists():
        try:
            report["video_analysis"] = inspect_video(original,run,args.output)
        except Exception as error:
            report["video_analysis_error"] = repr(error)
    try:
        plot(data,args.output)
    except Exception as error:
        report["plot_error"] = repr(error)
    write(args.output/"characterisation-summary.json", report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("mouse_calibration","checkpoint_observations")},indent=2))
