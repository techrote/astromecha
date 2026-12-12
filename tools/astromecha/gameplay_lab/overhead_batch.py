"""Sequential ABCCBA-style telemetry/recording controls on one actual runner.

High-rate disabled retains the existing low-rate observer and physical tool
snapshot assignments. It is deliberately not labelled wholly uninstrumented.
"""
import argparse
import json
import platform
from pathlib import Path
import subprocess
import sys

from characterise import stats, write
from metrics import distance, quaternion_angle


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--video",type=Path,required=True)
    p.add_argument("--source",required=True)
    p.add_argument("--export-run",required=True)
    p.add_argument("--browser",choices=["firefox","chromium"],default="firefox")
    p.add_argument("--scenario",choices=["overhead","overhead_idle"],default="overhead")
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    args.video.mkdir(parents=True,exist_ok=True)
    # Balanced forward/reverse order reduces one-way warm-cache/order bias.
    sequence=[("off-unrecorded",False,False),("on-unrecorded",True,False),
              ("on-recorded",True,True),("off-recorded",False,True),
              ("off-recorded",False,True),("on-recorded",True,True),
              ("on-unrecorded",True,False),("off-unrecorded",False,False)]
    report={"schema":2,"source":args.source,"scenario":args.scenario,"browser":args.browser,"host":platform.node(),
            "order":[],"conditions":{},"status":"COMPLETE",
            "basis":"Sequential eight-run forward/reverse 2x2 controls, fresh browser contexts and same ordinary-input scenario/seed. Timecode marker disabled throughout.",
            "limitations":["High-rate disabled still retains the low-frequency gameplay observer and tool snapshot assignments.",
                "Eight short samples are descriptive on one hosted CPU/browser; they do not establish owner-hardware overhead or statistical equivalence.",
                "Browser startup/cache history and host scheduling can vary despite balanced order; source/actions/observed seed and CPU metadata retained."]}
    root=Path(__file__).resolve().parents[3]
    for i,(label,enabled,record) in enumerate(sequence):
        name=f"{i+1:02d}-{label}"
        evidence=args.output/name
        video=args.video/name
        command=[sys.executable,str(Path(__file__).with_name("pilot.py")),"--site",str(args.site),
                 "--source",args.source,"--export-run",args.export_run,"--browser",args.browser,
                 "--scenario",args.scenario,"--definitions",str(root/"tests/astromecha/gameplay_scenarios/characterisation-002.json"),
                 "--binding-profile","candidate","--instrumentation",str(enabled).lower(),
                 "--sync-marker","false","--record",str(record).lower(),"--max-wall","450",
                 "--output",str(evidence),"--video",str(video)]
        completed=subprocess.run(command,timeout=720)
        row={"id":name,"condition":label,"highrate":enabled,"recorded":record,"exit_code":completed.returncode}
        if (evidence/"run.json").exists():
            run=json.loads((evidence/"run.json").read_text())
            row.update(status=run["status"],cold_start_ms=run.get("cold_start_ms"),environment=run.get("environment"))
            if run.get("initial_state") and run.get("last_state") and run.get("clock_start") and run.get("clock_end"):
                sim=(run["last_state"]["physics_tick"]-run["initial_state"]["physics_tick"])/60
                wall=(run["clock_end"]["browser_ms"]-run["clock_start"]["browser_ms"])/1000
                row.update(simulation_s=sim,wall_s=wall,wall_per_simulation_s=wall/sim if sim else None,
                           shots=run["last_state"]["shots"]-run["initial_state"]["shots"],
                           field_hits=run["last_state"]["field"]["hit_count"]-run["initial_state"]["field"]["hit_count"])
                start,end=run["clock_start"]["browser_ms"],run["clock_end"]["browser_ms"]
                frames=[f for f in (run.get("observation") or {}).get("frames",[]) if start<=f["ms"]<=end]
                row["browser_raf_interval_ms"]=stats(f["dt"] for f in frames if f["dt"]>0)
                observed=[s for s in (run.get("observation") or {}).get("samples",[]) if start<=s["ms"]<=end]
                row["engine_fps_monitor"]=stats(s["state"]["fps"] for s in observed)
                row["observation_window"]="Actual clock_start..clock_end workload, excludes startup, calibration and paused serialization."
                if args.scenario=="overhead_idle":
                    states=[run["initial_state"]]+[s["state"] for s in observed]+[run["last_state"]]
                    origin=run["initial_state"];orientation=origin.get("camera",{}).get("orientation")
                    checks={"position_from_initial_m":stats(distance(s["position"],origin["position"]) for s in states),
                            "speed_m_s":stats(s["speed"] for s in states),
                            "angular_speed_rad_s":stats(s["angular_speed"] for s in states),
                            "hull_forward_change":stats(distance(s["hull_forward"],origin["hull_forward"]) for s in states),
                            "camera_orientation_change_deg":stats(quaternion_angle(s.get("camera",{}).get("orientation"),orientation) for s in states)}
                    checks["stationary_verified"]=all(v.get("max",float("inf"))<1e-5 for v in checks.values())
                    row["stationary_observation"]=checks
            if enabled:
                subprocess.run([sys.executable,str(Path(__file__).with_name("highrate_analysis.py")),str(evidence)],timeout=120)
        if completed.returncode:
            report["status"]="COMPLETED_WITH_FAILURES"
        if args.scenario=="overhead_idle" and not row.get("stationary_observation",{}).get("stationary_verified"):
            report["status"]="COMPLETED_WITH_FAILURES"
        report["order"].append(row)
        write(args.output/"overhead-summary.json",report)
    for label,_,_ in sequence[:4]:
        selected=[r for r in report["order"] if r["condition"]==label]
        report["conditions"][label]={"runs":len(selected),"successful_runs":sum(r.get("status")=="SCRIPT_COMPLETE" for r in selected),
            "wall_per_simulation_s":stats(r.get("wall_per_simulation_s") for r in selected),
            "browser_raf_p95_ms":stats((r.get("browser_raf_interval_ms") or {}).get("p95") for r in selected),
            "engine_fps_monitor_median":stats((r.get("engine_fps_monitor") or {}).get("median") for r in selected)}
    write(args.output/"overhead-summary.json",report)
    print(json.dumps({"status":report["status"],"conditions":report["conditions"]},indent=2))
    raise SystemExit(0 if report["status"]=="COMPLETE" else 1)
