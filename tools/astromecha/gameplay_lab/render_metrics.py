"""Measure engine draw cadence separately from browser callbacks and video FPS."""
import json, math, statistics, sys
from pathlib import Path

MIXED_GAMEPLAY_SCENARIOS = frozenset(("esdf-compatibility", "esdf-combined",
                                    "esdf-stationkeeping", "cumulative-combined"))

def stats(values):
    v=sorted(x for x in values if math.isfinite(x))
    if not v: return {"n":0}
    return {"n":len(v), "median":statistics.median(v), "p90":v[math.ceil(.9*len(v))-1],
            "p95":v[math.ceil(.95*len(v))-1], "p99":v[math.ceil(.99*len(v))-1], "max":v[-1]}

def summarize(r):
    begin,end=r.get("render_window_start"),r.get("render_window_end")
    batches=r.get("render_batches",[])
    drops=max((b["payload"]["drops_total"] for b in batches),default=0)
    result={"source":r.get("source"),"status":r["status"],"scenario":r["scenario"],
            "environment":r.get("environment"),"recording":r.get("recording"),
            "requested":r.get("render_requested"),"observed":r.get("render_initial"),
            "webgl":r.get("render_context"),"engine_drops":drops,
            "browser_drops":r.get("render_browser_drops"),"error":r.get("error"),
            "limitations":["Draw-completion signal measures engine submission/completion cadence, not unique displayed frames or GPU execution time.",
                           "Physics tick delta assumes the measured segment is unpaused; any paused draw invalidates it.",
                           "Browser anchor state is the most recent observer sample and may be stale.",
                           "Actual internal 3D framebuffer dimensions are not independently read back; viewport scale setting and WebGL output are separate.",
                           "Matched ordinary inputs are not deterministic physics-tick replay."]}
    if not begin or not end:
        result["measurement_valid"]=False
        return result,[]
    rows=[f for b in batches for f in b["payload"]["frames"] if begin["tick"]<=f[1]<=end["tick"]]
    # Exclude capture-pause frames sharing the final physics tick, without
    # removing any pauses inside the actual requested measurement window.
    if begin.get("engine_us") is not None and end.get("engine_us") is not None:
        rows=[f for f in rows if begin["engine_us"]<=f[0]<=end["engine_us"]]
    result["frame_count"]=len(rows)
    if len(rows)<2:
        result["measurement_valid"]=False
        return result,rows
    times=[(x[0]-rows[0][0])/1e6 for x in rows]
    intervals=[(b[0]-a[0])/1000 for a,b in zip(rows,rows[1:])]
    duration=times[-1]
    ticks=rows[-1][1]-rows[0][1]
    hz=(r.get("render_initial") or {}).get("physics_hz")
    observed=(r.get("render_initial") or {})
    p=observed.get("projection_check") or {}
    projection_ok=(observed.get("profile")=="standard" and not p) or (
        p.get("same_viewport") and p.get("max_ray_origin_error_m",1)<=1e-6 and
        p.get("max_ray_direction_delta",1)<=1e-6)
    no_pause=not any(x[3] for x in rows)
    monotonic=all(x>0 for x in intervals) and all(b[1]>=a[1] for a,b in zip(rows,rows[1:]))
    single_generation=len({x[4] for x in rows})==1
    valid=(r["status"]=="SCRIPT_COMPLETE" and hz==60 and duration>0 and ticks>0 and no_pause
           and monotonic and single_generation and drops==0 and r.get("render_browser_drops")==0 and projection_ok)
    # Mixed gameplay intentionally includes console/focus pauses. Keep the
    # strict unpaused performance contract intact and report a separate clock.
    physical_rows = [sample for batch in r.get("instrumented_batches", [])
                     for sample in batch.get("payload", batch).get("samples", [])
                     if begin["tick"] <= sample["tick"] <= end["tick"]]
    physical_ticks = [sample["tick"] for sample in physical_rows]
    fixed_physics = bool(physical_rows) and all(
        abs(float(sample["physics_delta_s"])-1/60) < 1e-6 for sample in physical_rows)
    ordered_physics = all(b>a for a,b in zip(physical_ticks, physical_ticks[1:]))
    mixed_valid = (r["status"]=="SCRIPT_COMPLETE" and hz==60 and duration>0 and ticks>0
                   and monotonic and single_generation and drops==0
                   and r.get("render_browser_drops")==0 and projection_ok
                   and fixed_physics and ordered_physics
                   and r.get("instrumented_browser_drops")==0
                   and all(batch.get("payload",batch).get("dropped_total",0)==0
                           for batch in r.get("instrumented_batches", [])))
    result.update(mixed_gameplay_measurement_valid=bool(mixed_valid),
                  mixed_gameplay_physical_sample_count=len(physical_rows),
                  mixed_gameplay_sampled_simulation_s=sum(float(sample["physics_delta_s"]) for sample in physical_rows),
                  mixed_gameplay_wall_s=duration,
                  mixed_gameplay_note="Mixed wall time includes deliberate pauses; sample clock counts recorded physical steps, not global tick delta. Not a throughput-comparable benchmark.")
    result.update(measurement_valid=bool(valid),projection_ok=bool(projection_ok),paused_draws=sum(bool(x[3]) for x in rows),
                  single_generation=single_generation,frame_interval_ms=stats(intervals),
                  cpu_draw_callback_ms=stats([x[2]/1000 for x in rows if x[2]>=0]),
                  stalls_over_100ms=sum(x>100 for x in intervals),elapsed_draw_wall_s=duration,
                  simulated_seconds=ticks/60,physics_ticks_per_wall_s=ticks/duration if duration>0 else None,
                  real_time_ratio=ticks/60/duration if duration>0 else None,
                  engine_draws_per_wall_s=(len(rows)-1)/duration if duration>0 else None,
                  browser_window_elapsed_s=(end["ms"]-begin["ms"])/1000)
    if end["ms"]>begin["ms"]:
        result["browser_window_real_time_ratio"]=(end["tick"]-begin["tick"])/60/((end["ms"]-begin["ms"])/1000)
    obs=r.get("observation") or {}
    result["browser_raf_ms"]=stats([x["dt"] for x in obs.get("frames",[]) if begin["ms"]<=x["ms"]<=end["ms"]])
    ss=[x["state"] for x in obs.get("samples",[]) if begin["ms"]<=x["ms"]<=end["ms"]]
    for k in ("draw_calls","objects","primitives"):
        result[k]=stats([s["render_lab"][k] for s in ss if k in s.get("render_lab",{})])
    first=r.get("initial_state") or {}
    last=r.get("last_state") or {}
    result["physical_observations"]={"initial":{k:first.get(k) for k in ("speed","position","aim_cursor","camera_forward","hull_forward","shots","field")},
                                    "final":{k:last.get(k) for k in ("speed","position","aim_cursor","camera_forward","hull_forward","shots","field")},
                                    "peak_observed_speed":max((s["speed"] for s in ss),default=None)}
    return result,rows

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2)+"\n")

def main():
    p=Path(sys.argv[1])
    if len(sys.argv)==4:
        a=json.loads((p/"render-summary.json").read_text())
        b=json.loads((Path(sys.argv[2])/"render-summary.json").read_text())
        dest=Path(sys.argv[3])
        comparable=a["measurement_valid"] and b["measurement_valid"] and a["source"]==b["source"] and a["scenario"]==b["scenario"]
        pair={"comparable":comparable,"reference":a,"candidate":b,"note":"Same hosted job, fresh browser contexts; independent run states are not deterministic."}
        if comparable:
            pair["draw_cadence_speedup"]=b["engine_draws_per_wall_s"]/a["engine_draws_per_wall_s"]
            pair["median_interval_speedup"]=a["frame_interval_ms"]["median"]/b["frame_interval_ms"]["median"]
        write(dest/"pair.json",pair)
        from PIL import Image,ImageDraw
        for name in ("00-initial","99-final"):
            candidates=[p/(name+".png"),Path(sys.argv[2])/(name+".png")]
            if all(x.exists() for x in candidates):
                imgs=[Image.open(x).convert("RGB") for x in candidates]
                sheet=Image.new("RGB",(sum(i.width for i in imgs),max(i.height for i in imgs)+32))
                d=ImageDraw.Draw(sheet)
                x=0
                for i,label in zip(imgs,("Reference "+str(a["requested"]),"Candidate "+str(b["requested"]))):
                    sheet.paste(i,(x,32));d.text((x+8,8),label,fill="white");x+=i.width
                sheet.save(dest/(name+"-comparison.png"))
        print("RENDER_PAIR "+json.dumps({k:v for k,v in pair.items() if k not in ("reference","candidate")}),flush=True)
        return 0 if comparable else 1
    r=json.loads((p/"run.json").read_text())
    summary,rows=summarize(r)
    write(p/"render-summary.json",summary)
    print("RENDER_SUMMARY "+json.dumps({k:v for k,v in summary.items() if k not in ("physical_observations","environment")}),flush=True)
    if len(rows)>=2:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        t=[(x[0]-rows[0][0])/1e6 for x in rows]
        sim=[(x[1]-rows[0][1])/60 for x in rows]
        fig,ax=plt.subplots(2,1,figsize=(10,6),layout="constrained")
        ax[0].plot(t[1:],[(b[0]-a[0])/1000 for a,b in zip(rows,rows[1:])],linewidth=.7)
        ax[0].axhline(33.333,linestyle="--");ax[0].set_ylabel("Draw interval (ms)")
        ax[1].plot(t,sim,label="Physics clock");ax[1].plot(t,t,label="Real time",linestyle="--")
        ax[1].legend();ax[1].set_ylabel("Simulated seconds");ax[1].set_xlabel("Engine wall seconds")
        fig.savefig(p/"render-timing.png");plt.close(fig)
    mixed = len(sys.argv)==3 and sys.argv[2]=="--mixed-gameplay"
    if mixed and r["scenario"] not in MIXED_GAMEPLAY_SCENARIOS:
        raise SystemExit("Mixed clock gate is restricted to explicit ESDF and cumulative gameplay scenarios")
    return 0 if (summary.get("mixed_gameplay_measurement_valid",False) if mixed else summary["measurement_valid"]) else 1

if __name__=="__main__":
    raise SystemExit(main())
