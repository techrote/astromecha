"""Prepare bounded visual review of retained original browser evidence.

This tool never replays gameplay or upgrades failed qualification. It reads exact
source manifests, original screenshots and original continuous video, retains
file hashes, and emits small JPEG derivatives through authorized Actions logs.
The original downloaded artifact files are not modified.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw


def identity(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return {"name": path.name, "bytes": path.stat().st_size, "sha256": h.hexdigest()}


def jpeg_bytes(image, maximum):
    image = image.convert("RGB")
    for _ in range(7):
        for quality in (82, 72, 62, 52, 42, 32, 24):
            out = BytesIO()
            image.save(out, format="JPEG", quality=quality, optimize=True)
            data = out.getvalue()
            if len(data) <= maximum:
                return data, {"width": image.width, "height": image.height, "jpeg_quality": quality}
        image = image.resize((int(image.width * .85), int(image.height * .85)), Image.Resampling.LANCZOS)
    raise RuntimeError("Cannot produce bounded diagnostic JPEG")


def emit_image(image, output, name, provenance, limit):
    data, dimensions = jpeg_bytes(image, limit)
    path = output / (name + ".jpg")
    path.write_bytes(data)
    row = {"image_name": path.name, "mime": "image/jpeg", **dimensions,
           "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), **provenance}
    print("ASTROMECHA_REVIEW_IMAGE " + json.dumps({**row, "base64": base64.b64encode(data).decode("ascii")}), flush=True)
    return row


def compact_run(run):
    start, end = run.get("clock_start", {}), run.get("clock_end", {})
    wall = None
    if "host_monotonic_s" in start and "host_monotonic_s" in end:
        wall = end["host_monotonic_s"] - start["host_monotonic_s"]
    checkpoints = []
    for c in run.get("checkpoints", []):
        state = c.get("state", {})
        arm_rows = state.get("arms", {}).get("arms", [])
        grip = arm_rows[0].get("grip", {}) if arm_rows else {}
        checkpoints.append({"name": c.get("name"), "physics_tick": state.get("physics_tick"),
            "speed_m_s": state.get("speed"), "position_m": state.get("position"),
            "velocity_m_s": state.get("velocity"), "angular_speed": state.get("angular_speed"),
            "hull_forward": state.get("hull_forward"),
            "shots": state.get("shots"), "detached_cells": state.get("field", {}).get("detached_cells"),
            "grip_active": grip.get("active"), "grip_acquisitions": grip.get("acquisition_count"),
            "grip_release_reason": grip.get("release_reason"),
            "propulsion": state.get("propulsion_management"),
            "candidate": grip.get("candidate")})
    highrate = [s for b in run.get("instrumented_batches", []) for s in b.get("payload", {}).get("samples", [])]
    aim_samples = []
    for trial in run.get("recoil_aim_trials", []):
        if highrate:
            sample = min(highrate, key=lambda s: abs(s.get("tick", 0) - trial.get("physics_tick", 0)))
            aim_samples.append({k: v for k, v in sample.items() if k in ("tick", "position", "velocity")
                or any(t in k for t in ("aim", "camera", "hull", "physical_ray", "physical_hit", "muzzle", "view_hit"))})
    return {"source": run.get("source"), "scenario": run.get("scenario"),
        "status": run.get("status"), "error": run.get("error"), "traceback": run.get("traceback"),
        "last_actions": run.get("actions", [])[-12:],
        "failed_approach_tail": run.get("esdf_failed_approach_trace", [])[-6:],
        "environment": run.get("environment"),
        "wall_seconds": wall, "continuous_simulation_seconds": run.get("continuous_duration_simulation_s"),
        "continuous_generation": run.get("continuous_generation"),
        "checks": [{"case": c.get("case"), "pass": c.get("pass")} for c in run.get("checks", [])],
        "phases": [{"name": p.get("name"), "tick": p.get("tick"), "generation": p.get("generation")}
                   for p in run.get("cumulative_phases", [])],
        "checkpoints": checkpoints,
        "mechanical_checkpoints": [{"name": c.get("name"), "clock": c.get("clock"),
            "state": {k: c.get("state", {}).get(k) for k in ("physics_tick", "position", "velocity", "angular_speed", "hull_forward", "arm_course", "arms", "arm_assembly")},
            "mechanics": c.get("instrumented", {}).get("mechanics"),
            "hull_quaternion": c.get("instrumented", {}).get("hull_quaternion")}
            for c in run.get("checkpoints", []) if c.get("name") in ("07-anchored-hold", "08-pulled", "09-pushed", "failure", "esdf-grip-engaged", "esdf-reacquired")],
        "pull_observation": run.get("pull_observation"), "recoil_aim_trials": run.get("recoil_aim_trials"), "recoil_aim_samples": aim_samples,
        "native_first_contact": run.get("first_contact_measurement"),
        "native_first_force_contact": run.get("first_force_bearing_contact_measurement"),
        "coast_measurements": run.get("cumulative_coast_measurements"),
        "observation_capture": run.get("observation_capture"),
        "page_errors": run.get("page_errors"), "script_errors": run.get("script_errors"),
        "interpretation": "Original recorded result; image derivatives do not establish a passing gameplay or performance result."}


def video_sheet(video, output, prefix, provenance, limit, run):
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name,width,height,r_frame_rate",
        "-of", "json", str(video)], text=True))
    duration = float(probe["format"]["duration"])
    # Native evidence transfer can leave a long paused tail in the recorder.
    # Inspect the measured workload, not mostly the post-run console pause.
    candidates = [c for c in run.get("checkpoints", []) if c.get("clock", {}).get("browser_ms") is not None
                  and not c.get("name", "").startswith(("00a-", "00b-"))]
    if len(candidates) >= 2:
        selected = [candidates[round(i * (len(candidates) - 1) / 7)] for i in range(8)]
        times = [min(duration - .05, max(0., c["clock"]["browser_ms"] / 1000 + .05)) for c in selected]
        labels = [c.get("name", "checkpoint") for c in selected]
    else:
        begin = max(0., float(run.get("clock_start", {}).get("browser_ms", 0)) / 1000)
        end = min(duration, float(run.get("clock_end", {}).get("browser_ms", duration * 1000)) / 1000)
        times = [begin + (max(begin, end) - begin) * f for f in (.08, .20, .32, .44, .56, .68, .80, .92)]
        labels = ["workload sample"] * 8
    times = [round(t, 3) for t in times]
    sheet = Image.new("RGB", (1280, 408), (5, 12, 18))
    draw = ImageDraw.Draw(sheet)
    frames = []
    with tempfile.TemporaryDirectory(prefix="astromecha-review-frames-") as temp:
        for index, at in enumerate(times):
            frame = Path(temp) / (str(index) + ".png")
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(video),
                "-frames:v", "1", "-vf", "scale=320:180", "-y", str(frame)], check=True)
            image = Image.open(frame).convert("RGB")
            x, y = (index % 4) * 320, (index // 4) * 204
            sheet.paste(image, (x, y + 24))
            draw.text((x + 6, y + 5), "%.2fs %s" % (at, labels[index][:37]), fill=(225, 235, 242))
            frames.append({"requested_seek_s": at, "checkpoint": labels[index], "frame_png_sha256": identity(frame)["sha256"]})
    video_identity = identity(video)
    row = emit_image(sheet, output, prefix + "-continuous-video-contact-sheet",
        {**provenance, "derivation": "Eight representative frames decoded from unchanged continuous original video",
         "video": video_identity, "frame_requests": frames,
         "timing_note": "Representative positions estimated from retained browser navigation clocks; video/page start offset is not independently measured. No subframe synchronization claim."}, limit)
    return {"video": video_identity, "probe": probe, "frames": frames, "sheet": row}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--source-run", required=True)
    parser.add_argument("--artifact-id")
    parser.add_argument("--max-jpeg-bytes", type=int, default=40000)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifests = []
    for index, path in enumerate(sorted(args.input.rglob("run.json"))):
        run = json.loads(path.read_text())
        if run.get("source", {}).get("commit") != args.source:
            raise RuntimeError("Downloaded evidence has different application source: " + str(path))
        artifact = path.relative_to(args.input).parts[0]
        prefix = "%02d-%s" % (index + 1, artifact)
        # Keep paths compact while preserving the exact full artifact name in
        # each embedded provenance record and the machine-readable manifest.
        prefix = prefix[:100]
        provenance = {"source": run["source"], "source_run": args.source_run,
            "artifact_name": artifact, "artifact_id": args.artifact_id, "run_json": identity(path), "qualification_status": run.get("status")}
        summary = compact_run(run)
        (args.output / (prefix + "-summary.json")).write_text(json.dumps(summary, indent=2) + "\n")
        print("ASTROMECHA_REVIEW_SUMMARY " + json.dumps({**provenance, "summary": summary}), flush=True)
        images = []
        for name in ("00a-cumulative-help", "00b-physical-diagnostics", "06b-visible-grip-propulsion-inhibit",
                     "07b-oblique-arm-view", "17-independent-camera-after-excavation", "failure"):
            screenshot = path.parent / (name + ".png")
            if not screenshot.is_file():
                continue
            images.append(emit_image(Image.open(screenshot), args.output, prefix + "-" + name,
                {**provenance, "derivation": "Bounded JPEG derivative of unchanged original gameplay screenshot",
                 "original_screenshot": identity(screenshot)}, args.max_jpeg_bytes))
        videos = []
        candidates = list(path.parent.parent.rglob("gameplay.webm"))
        if len(candidates) == 1:
            videos.append(video_sheet(candidates[0], args.output, prefix, provenance, args.max_jpeg_bytes, run))
        else:
            print("ASTROMECHA_REVIEW_LIMITATION " + json.dumps({**provenance,
                "reason": "Expected one original continuous gameplay video", "video_candidates": len(candidates)}), flush=True)
        manifests.append({**provenance, "images": images, "videos": videos})
    for path in sorted(args.input.rglob("browser-report.json")):
        report = json.loads(path.read_text())
        if report.get("source", {}).get("commit") != args.source:
            raise RuntimeError("Browser report source mismatch")
        provenance = {"source": report["source"], "source_run": args.source_run,
            "artifact_id": args.artifact_id, "artifact_name": path.relative_to(args.input).parts[0],
            "browser_report": identity(path), "qualification_status": report.get("status")}
        observations = []
        for item in sorted(path.parent.rglob("*.json")):
            if item.name in ("browser-report.json", "capture.json"):
                continue
            data = json.loads(item.read_text())
            if isinstance(data, dict):
                observations.append({"file": str(item.relative_to(path.parent)),
                    **{k: data.get(k) for k in ("status", "error", "traceback", "checks", "page_errors", "script_errors") if k in data}})
        print("ASTROMECHA_REVIEW_SUMMARY " + json.dumps({**provenance, "report": report, "observations": observations}), flush=True)
        images = []
        for shot in sorted(path.parent.rglob("*.png"))[:6]:
            images.append(emit_image(Image.open(shot), args.output, "browser-" + path.relative_to(args.input).parts[0][:80] + "-" + shot.stem,
                {**provenance, "derivation": "Bounded derivative of original browser gate screenshot",
                 "original_screenshot": identity(shot)}, args.max_jpeg_bytes))
        manifests.append({**provenance, "images": images, "videos": []})
    if not manifests:
        raise RuntimeError("No original run.json or browser-report.json evidence was downloaded")
    manifest = {"schema": 1, "source": args.source, "source_run": args.source_run,
        "scope": "Read-only visual evidence review; qualification status retained verbatim", "artifacts": manifests}
    (args.output / "review-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("ASTROMECHA_REVIEW_COMPLETE " + json.dumps({"artifacts": len(manifests),
        "images": sum(len(x["images"]) + len(x["videos"]) for x in manifests),
        "source": args.source}), flush=True)


if __name__ == "__main__":
    main()
