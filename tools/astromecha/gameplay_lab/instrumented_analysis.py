"""Evaluate the separate instrumented specimen; no invented geometric observations."""
import json,math,statistics,sys
from pathlib import Path
from metrics import quaternion_angle,distance
p=Path(sys.argv[1])
r=json.loads((p/"run.json").read_text())
b=r.get("instrumented_batches") or []
samples=[s for row in b for s in row["payload"]["samples"]]
shots=[s for row in b for s in row["payload"]["shots"]]
def stats(v):
    v=sorted(x for x in v if x is not None and math.isfinite(x))
    return {"n":len(v),"median":statistics.median(v),"p95":v[math.ceil(.95*len(v))-1],"max":v[-1]} if v else {"n":0}
classes={"same_collider":0,"limited":0,"no_view_hit":0,"no_physical_hit":0,"different_collider":0,"unprojectable":0}
errors=[];norm=[];times=[];rates=[];quiet=[];intent=[];hull=[];acc=[];rate_t=[];previous_rate=None
for s in samples:
    if s["aim_limited"]:key="limited"
    elif not s["view_hit_id"]:key="no_view_hit"
    elif not s["physical_hit_id"]:key="no_physical_hit"
    elif s["view_hit_id"]!=s["physical_hit_id"]:key="different_collider"
    elif s["projected_impact"] is None:key="unprojectable"
    else:
        key="same_collider"
        errors.append(distance(s["aim_screen"],s["projected_impact"]))
        norm.append(math.hypot((s["aim_screen"][0]-s["projected_impact"][0])/s["viewport"][0],
                               (s["aim_screen"][1]-s["projected_impact"][1])/s["viewport"][1]))
        times.append(s["tick"]/60)
    classes[key]+=1
for a,c in zip(samples,samples[1:]):
    dt=(c["engine_us"]-a["engine_us"])/1e6
    if dt<=0:continue
    ca=quaternion_angle(a["camera_quaternion"],c["camera_quaternion"])
    ha=quaternion_angle(a["hull_quaternion"],c["hull_quaternion"])
    if ca is None or ha is None:continue
    rate=ca/dt
    rates.append(rate);hull.append(ha/dt);rate_t.append(c["tick"]/60)
    if previous_rate is not None:acc.append(abs(rate-previous_rate)/dt)
    previous_rate=rate
    if any(z["camera_freelook"] or z["camera_recenter"] for z in (a,c)):intent.append(rate)
    elif not any(z["camera_blocked"] or z["camera_recovery"] for z in (a,c)):quiet.append(rate)
report={"source":r.get("source"),"status":r["status"],"scenario":r["scenario"],"samples":len(samples),
        "batches":len(b),"shots_observed":len(shots),"receipt_count_gaps":sum(max(0,s["observed_count_delta"]-1) for s in shots),
        "shots_hit":sum(s["hit"] for s in shots),"observer_drops":max([x["payload"]["dropped_total"] for x in b],default=0),
        "browser_drops":r.get("instrumented_browser_drops"),"automation_samples":sum(s["automation_enabled"] or s["aim_override_enabled"] for s in samples),
        "observer_sample_us":stats([s["observer_sample_us"] for s in samples]),
        "sample_classes":classes,"screen_error_px_same_collider":stats(errors),"normalized_error_same_collider":stats(norm),
        "fire_requested_samples":sum(s["fire_requested"] for s in samples),
        "fire_requested_limited_samples":sum(s["fire_requested"] and s["aim_limited"] for s in samples),
        "fire_requested_eligible_samples":sum(s["fire_requested"] and s["fire_eligible"] for s in samples),
        "camera_quaternion_rate_deg_s":stats(rates),"camera_quaternion_rate_quiet_deg_s":stats(quiet),
        "camera_quaternion_rate_intentional_deg_s":stats(intent),"hull_quaternion_rate_deg_s":stats(hull),
        "camera_rate_change_deg_s2":stats(acc),
        "camera_blocked_samples":sum(s["camera_blocked"] for s in samples),
        "limitations":["Nominal 20 Hz physics-phase sample of latest tool and camera states; not atomic render/shot timing.",
            "Same-collider projected error is descriptive geometric aim correspondence, not per-shot hit accuracy.",
            "Requested-fire samples are not shot attempts or cadence opportunities.",
            "Engine monotonic time and browser batch-receipt time are not a fully calibrated presentation/video PTS mapping.",
            "No contact receipts; no human motion-sickness threshold."]}
(p/"instrumented-summary.json").write_text(json.dumps(report,indent=2)+"\n")
(p/"instrumented-shot-receipts.json").write_text(json.dumps(shots,indent=2)+"\n")
if samples:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,1,figsize=(11,7),layout="constrained")
    axs[0].plot(rate_t,rates,label="Camera");axs[0].plot(rate_t,hull,label="Hull");axs[0].set_ylabel("deg/s (engine wall clock)");axs[0].legend()
    axs[1].scatter(times,errors,s=4,label="same-collider valid samples");axs[1].set_ylabel("projected error (viewport px)");axs[1].legend()
    for ax in axs:ax.set_xlabel("nominal physics-clock seconds");ax.grid(alpha=.3)
    fig.savefig(p/"instrumented-aim-camera.png")
print(json.dumps(report,indent=2))
if not samples or report["automation_samples"] or report["observer_drops"] or report["browser_drops"]:
    raise SystemExit(1)
