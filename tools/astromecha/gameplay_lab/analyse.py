"""Analyse actual retained evidence; unavailable geometry stays unavailable."""
import json, math, statistics, subprocess, sys
from metrics import locked_motion
from pathlib import Path

out, video = map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
def write(name,data):
    (out/name).write_text(json.dumps(data,indent=2)+"\n")
def cmd(args):
    return subprocess.run(args,capture_output=True,text=True,timeout=180)
def stats(values):
    values=sorted(v for v in values if math.isfinite(v))
    if not values:return {"n":0}
    return {"n":len(values),"median":statistics.median(values),"p95":values[math.ceil(.95*len(values))-1],"max":values[-1]}
def angle(a,b):
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    if na==0 or nb==0:return None
    return math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))/na/nb))))
def distance(a,b):
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
report={"limitations":["Unmodified observer nominal 5 Hz: no delivered force, quaternion, physical aim/impact projection, target range or shot eligibility. Forward-vector changes do not observe roll. Browser rAF cadence is not unique game render cadence. No numerical motion-comfort claim.","Video start is only bracketed by context/page creation; event offsets are approximate, not frame-accurate. No claim of medically validated thresholds.","Seed is observed from normal field, not directly set. Geometry-aware aiming, obstacle distance, out-of-arc classification, actual latency, and repeat/recording-overhead comparisons remain open."]}
if (out/"run.json").exists():
    r=json.loads((out/"run.json").read_text())
    obs=r.get("observation") or {}; samples=obs.get("samples",[])
    events=obs.get("events",[])
    report.update(status=r["status"],scenario=r["scenario"],source=r.get("source"),samples=len(samples),
                  events=len(events),page_errors=r.get("page_errors"),http_errors=[x for x in r.get("responses",[]) if x["status"]>=400],error=r.get("error"))
    report["frame_interval_ms"]=stats([x["dt"] for x in obs.get("frames",[]) if x["dt"]>=0])
    total=locked_motion(events,0,float("inf"))
    report["trusted_locked_mouse_displacement_px"]={"x":total[0],"y":total[1]}
    report["mouse_calibration"]=[]
    for action in r.get("actions",[]):
        if action["action"]=="move":
            actual=locked_motion(events,action["start"]["browser_ms"],action["end"]["browser_ms"])
            requested=action["args"]
            report["mouse_calibration"].append({"requested_px":requested,"observed_trusted_locked_px":actual,
                "matches":actual==requested})
    report["command_roundtrip_ms"]=stats([x["end"]["browser_ms"]-x["start"]["browser_ms"] for x in r.get("actions",[]) if "end" in x])
    if samples:
        a=samples[0]["state"]
        b=r.get("final_workload_state") or r.get("last_state") or samples[-1]["state"]
        speed=[x["state"]["speed"] for x in samples]
        first=r.get("initial_state") or a
        engine_tick_seconds=(b["physics_tick"]-first["physics_tick"])/60
        physical=[s for batch in r.get("instrumented_batches",[]) for s in batch["payload"].get("samples",[])
                  if first["physics_tick"]<=s["tick"]<=b["physics_tick"] and "simulation_s" in s]
        if len(physical)>1:
            duration=physical[-1]["simulation_s"]-physical[0]["simulation_s"]
            duration_basis="Delta-integrated physical simulation clock within workload bounds; pause excluded. Endpoint observation-phase uncertainty remains."
        else:
            bounded=[s for s in samples if first["physics_tick"]<=s["state"]["physics_tick"]<=b["physics_tick"]]
            duration=sum(max(0,y["state"]["physics_tick"]-x["state"]["physics_tick"])/60
                         for x,y in zip(bounded,bounded[1:]) if not x["state"].get("paused") and not y["state"].get("paused"))
            duration_basis="Low-frequency observed unpaused intervals only; conservative boundary omissions up to observation cadence. Engine ticks can continue during pause."
        report.update(engine_tick_elapsed_seconds=engine_tick_seconds,simulation_duration_basis=duration_basis)
        report.update(simulated_seconds=duration,target_seconds=r["definition"]["target_s"],duration_floor_met=duration>=r["definition"]["target_s"],
                      path_sampled_m=sum(distance(x["state"]["position"],y["state"]["position"]) for x,y in zip(samples,samples[1:])),
                      speed_m_s=stats(speed),final_speed_m_s=b["speed"],shots=b["shots"]-first["shots"],
                      field_hits=b["field"]["hit_count"]-first["field"]["hit_count"],detached_mass_kg=b["field"]["detached_mass_kg"]-first["field"]["detached_mass_kg"],
                      fragments=b["field"]["fragments"]-first["field"]["fragments"],observed_seed=b["field"]["seed"])
        # Associate actual trusted keyboard events with nearest read-only samples;
        # do not claim exact contact-free stopping distance or input latency.
        braking=[]
        pressed=None
        for event in events:
            if not event.get("trusted") or event.get("key")!="KeyB":continue
            if event["type"]=="keydown":pressed=event["ms"]
            elif event["type"]=="keyup" and pressed is not None:
                start_sample=min(samples,key=lambda x:abs(x["ms"]-pressed))
                end_sample=min(samples,key=lambda x:abs(x["ms"]-event["ms"]))
                path=[x for x in samples if pressed<=x["ms"]<=event["ms"]]
                braking.append({"hold_seconds":(event["ms"]-pressed)/1000,
                    "speed_start":start_sample["state"]["speed"],"speed_end":end_sample["state"]["speed"],
                    "straight_line_displacement_m":distance(start_sample["state"]["position"],end_sample["state"]["position"]),
                    "sampled_path_m":sum(distance(x["state"]["position"],y["state"]["position"]) for x,y in zip(path,path[1:])),
                    "sample_offsets_ms":[start_sample["ms"]-pressed,end_sample["ms"]-event["ms"]]})
                pressed=None
        report["braking_observations"]=braking
        report["centering_cosine"]=stats([x["state"]["centered"] for x in samples])
        c_rates=[];h_rates=[];c_times=[];c_values=[];h_values=[]
        for x,y in zip(samples,samples[1:]):
            dt=(y["ms"]-x["ms"])/1000
            if dt<=0:continue
            c=angle(x["state"]["camera_forward"],y["state"]["camera_forward"]);h=angle(x["state"]["hull_forward"],y["state"]["hull_forward"])
            if c is not None and h is not None:
                c_rates.append(c/dt);h_rates.append(h/dt);c_times.append((y["ms"]-samples[0]["ms"])/1000);c_values.append(c/dt);h_values.append(h/dt)
        report["camera_forward_deg_s"]=stats(c_rates);report["hull_forward_deg_s"]=stats(h_rates)
        # Requested mouse-only windows, exclude fire, explicit orbit and steering
        # by using named checkpoints with known action chronology.
        cps={x["name"]:x for x in r.get("checkpoints",[])}
        for name in ("02-aim-left","03-aim-right","04-wide-aim"):
            if name in cps:
                point=cps[name]["state"]
                report.setdefault("aim_checkpoints",{})[name]={"cursor":point["aim_cursor"],"camera_forward":point["camera_forward"],"hull_forward":point["hull_forward"]}
        if "01-center" in cps and "02-aim-left" in cps:
            x,y=cps["01-center"]["state"],cps["02-aim-left"]["state"]
            report["initial_mouse_only_change"]={"cursor_normalized_distance":distance(x["aim_cursor"],y["aim_cursor"]),
                "camera_forward_degrees":angle(x["camera_forward"],y["camera_forward"]),"hull_forward_degrees":angle(x["hull_forward"],y["hull_forward"])}
        clock=r.get("clock_start")
        if clock:
            origin=clock["host_monotonic_s"]-clock["browser_ms"]/1000
            page_start=r["page_created_monotonic_s"]
            write("event-index.json",{"basis":"Approximate browser-to-host monotonic conversion, offset relative to page creation; not verified against video PTS",
                "calibration_roundtrip_ms":clock["roundtrip_ms"],
                "actions":[{"action":x["action"],"args":x["args"],"tick":x["tick"],"approx_video_s":origin+x["start"]["browser_ms"]/1000-page_start} for x in r["actions"]],
                "checkpoints":[{"name":x["name"],"tick":x["state"]["physics_tick"],"approx_video_s":origin+x["clock"]["browser_ms"]/1000-page_start} for x in r["checkpoints"]]})
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            t=[(x["ms"]-samples[0]["ms"])/1000 for x in samples]
            fig,axs=plt.subplots(4,1,figsize=(11,10),sharex=False,layout="constrained")
            axs[0].plot(t,speed,label="speed m/s");axs[0].plot(t,[x["state"]["main_throttle"] for x in samples],label="requested throttle");axs[0].legend()
            axs[1].plot(c_times,c_values,label="camera forward");axs[1].plot(c_times,h_values,label="hull forward");axs[1].set_ylabel("deg/s");axs[1].legend()
            axs[2].plot(t,[x["state"]["aim_cursor"][0] for x in samples],label="cursor x");axs[2].plot(t,[x["state"]["aim_cursor"][1] for x in samples],label="cursor y");axs[2].legend()
            axs[3].plot(t,[x["state"]["shots"] for x in samples],label="shots");axs[3].plot(t,[x["state"]["field"]["detached_cells"] for x in samples],label="detached cells");axs[3].legend()
            for ax in axs:ax.set_xlabel("browser seconds since first observer sample");ax.grid(alpha=.3)
            fig.savefig(out/"telemetry.png");plt.close(fig)
        except Exception as e:report["plot_error"]=repr(e)
else:
    report["status"]="NO_RUN_JSON"
# Keep decoding evidence separately; recording errors are never silently ignored.
source=video/"gameplay.webm"
if source.exists():
    mp4=video/"gameplay.mp4"
    conversion=cmd(["ffmpeg","-nostdin","-y","-i",str(source),"-c:v","libx264","-preset","veryfast","-crf","25","-pix_fmt","yuv420p","-movflags","+faststart",str(mp4)])
    report["conversion_exit"]=conversion.returncode
    if conversion.returncode==0:
        probe=cmd(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(mp4)])
        if probe.returncode==0:
            info=json.loads(probe.stdout);report["video_probe"]=info
            length=float(info["format"]["duration"])
            interval=max(1,length/12)
            sheet=cmd(["ffmpeg","-nostdin","-y","-i",str(mp4),"-vf",f"fps=1/{interval},scale=320:180,tile=4x3","-frames:v","1",str(out/"contact-sheet.png")])
            report["contact_sheet_exit"]=sheet.returncode
            # Changing frame evidence from scene-difference filter; not unique
            # rendered FPS (HUD, duplicate presentation, compression affect it).
            change=cmd(["ffmpeg","-nostdin","-i",str(mp4),"-vf","select='gt(scene,0.005)',showinfo","-an","-f","null","-"])
            report["scene_change_observations"]=sum("pts_time:" in l for l in change.stderr.splitlines())
            report["scene_change_scan_exit"]=change.returncode
            # Derived highlights are explicitly not continuous original footage.
            index_path=out/"event-index.json"
            if index_path.exists():
                index=json.loads(index_path.read_text())
                selected=[x for x in index["checkpoints"] if x["name"] not in ("00-initial","99-final")][:4]
                clips=[]
                for i,event in enumerate(selected):
                    start=max(0,event["approx_video_s"]-4)
                    span=min(8,length-start)
                    if span<=0:continue
                    clip=video/("highlight-part-%d.mp4"%i)
                    res=cmd(["ffmpeg","-nostdin","-y","-ss",str(start),"-i",str(mp4),"-t",str(span),
                        "-c:v","libx264","-preset","veryfast","-crf","25","-pix_fmt","yuv420p","-an",str(clip)])
                    if res.returncode==0:clips.append((clip,event["name"],start,span))
                if clips:
                    listing=video/"highlight-concat.txt"
                    listing.write_text("".join("file '"+x[0].name+"'\n" for x in clips))
                    res=cmd(["ffmpeg","-nostdin","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(video/"highlight.mp4")])
                    report["highlight_exit"]=res.returncode
                    report["highlight_segments"]=[{"checkpoint":x[1],"source_start_s":x[2],"duration_s":x[3]} for x in clips]
                    listing.unlink()
                    for x in clips:x[0].unlink()
            report["video_visual_review"]="Pending human/AI review; nonzero change metric alone is not proof of gameplay."
write("summary.json",report)
print(json.dumps({k:v for k,v in report.items() if k!="video_probe"},indent=2))
