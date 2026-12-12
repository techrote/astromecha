"""Summarise downloaded Mission 002 runs and create explicitly resampled comparisons."""
import argparse
from bisect import bisect_left
import json
from pathlib import Path
import statistics
import subprocess

from characterise import streams, stats, write


def timeline(run, sync, checkpoint="tether-origin"):
    data = streams(run)
    clocks = data["clock_pairs"]
    if not clocks or sync.get("status") != "VALIDATED_VISIBLE_CODES":
        raise ValueError("comparison requires observed bridge clocks and video timecode validation")
    offset = statistics.median(c["browser_ms"]-(c["engine_before_us"]+c["engine_after_us"])/2000 for c in clocks)
    start = next(c for c in run["checkpoints"] if c["name"] == checkpoint)
    tick = start["state"]["physics_tick"]
    selected = [r for r in data["renders"] if r["tick"] >= tick]
    if len(selected) < 2:
        raise ValueError("comparison has insufficient post-checkpoint rendered observations")
    origin = selected[0]["simulation_s"]
    rows = []
    for render in selected:
        sim = render["simulation_s"]-origin
        video = render["engine_us"]/1e6+offset/1000-sync["browser_s_minus_video_s"]
        if video < 0:
            continue
        if rows and sim <= rows[-1][0]:
            continue
        rows.append((sim, video))
    return rows


def interpolate(rows, target):
    i = bisect_left(rows, (target, float("-inf")))
    if i <= 0:
        return rows[0][1]
    if i >= len(rows):
        return rows[-1][1]
    a, b = rows[i-1], rows[i]
    f = (target-a[0])/(b[0]-a[0])
    return a[1]+f*(b[1]-a[1])


class VideoCursor:
    def __init__(self, path):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise ValueError("video cannot be decoded: " + str(path))
        self.current = None
        self.seconds = -1

    def at(self, seconds):
        while self.seconds < seconds:
            ok, image = self.cap.read()
            if not ok:
                break
            self.current = image
            self.seconds = self.cap.get(self.cv2.CAP_PROP_POS_MSEC)/1000
        if self.current is None:
            raise ValueError("video has no decoded frame")
        return self.current

    def close(self):
        self.cap.release()


def comparison(a, b, output, seconds=56, checkpoint="tether-origin"):
    import cv2
    import numpy as np
    left = json.loads((a/"run.json").read_text())
    right = json.loads((b/"run.json").read_text())
    ls = json.loads((a/"sync-validation.json").read_text())
    rs = json.loads((b/"sync-validation.json").read_text())
    lt, rt = timeline(left, ls, checkpoint), timeline(right, rs, checkpoint)
    duration = min(seconds, lt[-1][0], rt[-1][0])
    def video_for(report_dir):
        candidates = list(report_dir.rglob("gameplay.webm"))
        sibling = report_dir.parent/report_dir.name.replace("-reports", "-footage")
        candidates += list(sibling.rglob("gameplay.webm"))
        # Local retrieval may keep video/ beside evidence/.
        candidates += list((report_dir.parent/"video").glob("gameplay.webm"))
        if not candidates:
            raise FileNotFoundError("retained original video absent for " + str(report_dir))
        return candidates[0]
    lv, rv = VideoCursor(video_for(a)), VideoCursor(video_for(b))
    destination = output/"comparison-intermediate.mp4"
    writer = cv2.VideoWriter(str(destination), cv2.VideoWriter_fourcc(*"mp4v"), 25, (1280,416))
    if not writer.isOpened():
        raise RuntimeError("comparison encoder unavailable")
    frame_count = int(duration*25)
    try:
        for index in range(frame_count):
            t = index/25
            l = cv2.resize(lv.at(interpolate(lt,t)), (640,360))
            r = cv2.resize(rv.at(interpolate(rt,t)), (640,360))
            frame = np.zeros((416,1280,3),dtype=np.uint8)
            frame[56:,:640], frame[56:,640:] = l, r
            cv2.putText(frame,left["scenario"]+" | "+str(left["source"]["commit"])[:10],(12,22),cv2.FONT_HERSHEY_SIMPLEX,.55,(230,230,230),1,cv2.LINE_AA)
            cv2.putText(frame,right["scenario"]+" | "+str(right["source"]["commit"])[:10],(652,22),cv2.FONT_HERSHEY_SIMPLEX,.55,(230,230,230),1,cv2.LINE_AA)
            cv2.putText(frame,"ANALYTICAL RESAMPLING | simulation +%.2fs | original frames held/skipped; not native pacing"%t,(12,46),cv2.FONT_HERSHEY_SIMPLEX,.52,(100,210,250),1,cv2.LINE_AA)
            writer.write(frame)
    finally:
        writer.release();lv.close();rv.close()
    identity=(str(left["source"]["commit"])[:8]+"-vs-"+str(right["source"]["commit"])[:8])
    target = output/(left["scenario"]+"-vs-"+right["scenario"]+"-"+identity+"-"+checkpoint+"-simulation-aligned.mp4")
    conversion = subprocess.run(["ffmpeg","-nostdin","-y","-i",str(destination),"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-movflags","+faststart",str(target)],capture_output=True,text=True,timeout=180)
    if conversion.returncode:
        raise RuntimeError(conversion.stderr[-2000:])
    destination.unlink()
    receipt = {"left":str(a),"right":str(b),"output":target.name,"duration_s":duration,"frames":frame_count,
        "alignment":"Common elapsed simulation time after observed "+checkpoint+" checkpoint, interpolated through retained render/bridge/video-marker clocks.",
        "left_sync_uncertainty_s":ls.get("conservative_observed_alignment_uncertainty_s"),
        "right_sync_uncertainty_s":rs.get("conservative_observed_alignment_uncertainty_s"),
        "limitations":["Derived comparison holds/skips original encoded frames; it cannot qualify native pacing or subjective comfort.",
            "Equal simulation time does not force equal input event arrival or physics trajectories; ordinary tick-targeted scenarios remain measured separately.",
            "Original unaltered continuous WebM is retained in the source artifacts."]}
    write(output/(target.stem+".json"),receipt)
    return receipt


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    records=[]
    paths={}
    for path in sorted(args.root.rglob("characterisation-summary.json")):
        obj=json.loads(path.read_text())
        if "scenario" not in obj:
            continue
        records.append({"evidence":str(path.parent),**obj})
        if obj.get("status")=="SCRIPT_COMPLETE":
            paths.setdefault(obj["scenario"],path.parent)
    report={"schema":1,"runs":records,"comparisons":[],"comparison_failures":[]}
    for alternative in ("tether_radial","tether_elastic_3d"):
        if "tether_rigid" in paths and alternative in paths:
            try:
                report["comparisons"].append(comparison(paths["tether_rigid"],paths[alternative],args.output))
            except Exception as error:
                report["comparison_failures"].append({"alternative":alternative,"error":repr(error)})
    for alternative in ("tether_radial_soft_clean","tether_elastic_3d_clean"):
        if "tether_rigid_clean" in paths and alternative in paths:
            try:
                report["comparisons"].append(comparison(paths["tether_rigid_clean"],paths[alternative],args.output))
            except Exception as error:
                report["comparison_failures"].append({"alternative":alternative,"error":repr(error)})
    regressions=[r for r in records if r["scenario"]=="research_regressions" and r["status"]=="SCRIPT_COMPLETE"]
    original=next((r for r in regressions if "uncorrected-regressions" in r["evidence"]),None)
    corrected=next((r for r in regressions if "uncorrected-regressions" not in r["evidence"]),None)
    if original and corrected:
        try:
            report["comparisons"].append(comparison(Path(original["evidence"]),Path(corrected["evidence"]),args.output,60,"transition-origin"))
        except Exception as error:
            report["comparison_failures"].append({"alternative":"correction_regressions","error":repr(error)})
    recovery=[r for r in records if r["scenario"]=="camera_recovery_regressions" and r["status"]=="SCRIPT_COMPLETE"]
    before=next((r for r in recovery if "before-recovery" in r["evidence"]),None)
    after=next((r for r in recovery if "corrected-recovery" in r["evidence"]),None)
    if before and after:
        for checkpoint,seconds in (("obstruction-approach",58),("elastic-before-pause",10)):
            try:
                report["comparisons"].append(comparison(Path(before["evidence"]),Path(after["evidence"]),args.output,seconds,checkpoint))
            except Exception as error:
                report["comparison_failures"].append({"alternative":"recovery_"+checkpoint,"error":repr(error)})
    write(args.output/"comparative-summary.json",report)
    lines=["# ASTROMECHA Mission 002 comparative evidence","",
           "These measurements describe automated ordinary-input execution. Human control feel and comfort remain owner decisions.","",
           "| Scenario | Browser | Source | Script | Shots / physical hits | Spring-state displacement p95 (m) | Actual camera-to-nominal offset max (m) | Lock error p95 (deg) |","|---|---|---|---|---:|---:|---:|---:|"]
    for row in records:
        aim=row.get("aim",{});cam=row.get("camera",{})
        lines.append("| %s | %s | `%s` | %s | %s / %s | %s | %s | %s |"%(row["scenario"],row.get("browser"),str((row.get("source") or {}).get("commit",""))[:12],row["status"],aim.get("shot_receipts"),aim.get("physical_hit_receipts"),cam.get("spring_displacement_m",{}).get("p95"),cam.get("tether_displacement_m",{}).get("max"),cam.get("locked_render_hull_quaternion_error_deg",{}).get("p95")))
    lines += ["","## Comparison provenance","", "Side-by-side clips, when generated, are explicitly resampled to measured simulation time. Original footage remains necessary for pacing assessment.",""]
    for failure in report["comparison_failures"]:
        lines.append("- Comparison unavailable: "+json.dumps(failure))
    (args.output/"comparative-report.md").write_text("\n".join(lines)+"\n")
    print(json.dumps({"runs":len(records),"comparisons":len(report["comparisons"]),"failures":report["comparison_failures"]},indent=2))
