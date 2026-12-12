"""Run a real software-rendered application under an owned, bounded Xorg server.

Xorg and Godot share one subprocess network namespace; no user desktop is used.
The resulting wall time is uncontrolled host evidence, not owner GPU acceptance.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import time


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", default="godot")
    parser.add_argument("--script", default="res://tests/astromecha/render_preview.gd")
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--render-fps", type=int, default=60, help="Scripted simulation clock; not a hardware FPS claim")
    parser.add_argument("--marker", default="ASTROMECHA_RENDER_RESULT ")
    parser.add_argument("--snapshots", action="store_true", help="Route-only: render requested photographs while simulating every physics tick")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if not shutil.which("Xorg"):
        raise RuntimeError("Xorg dummy renderer unavailable")
    config = args.output / "xorg.conf"
    config.write_text('''Section "ServerFlags"
 Option "AutoAddDevices" "false"
 Option "AllowMouseOpenFail" "true"
 Option "DontVTSwitch" "true"
EndSection
Section "Device"
 Identifier "ASTROMECHA dummy"
 Driver "dummy"
 VideoRam 256000
EndSection
Section "Monitor"
 Identifier "ASTROMECHA monitor"
 HorizSync 5.0-1000.0
 VertRefresh 5.0-200.0
 Modeline "1920x1080_60" 173.00 1920 2048 2248 2576 1080 1083 1088 1120 -HSync +VSync
EndSection
Section "Screen"
 Identifier "ASTROMECHA screen"
 Device "ASTROMECHA dummy"
 Monitor "ASTROMECHA monitor"
 DefaultDepth 24
 SubSection "Display"
  Depth 24
  Modes "1920x1080_60"
  Virtual 1920 1080
 EndSubSection
EndSection
''', encoding="utf-8")
    # Dedicated display. TCP is local to this tool process namespace.
    display = 151
    while Path(f"/tmp/.X{display}-lock").exists():
        display += 1
    with (args.output / "xorg-stdout.log").open("w") as xlog:
        server = subprocess.Popen(["Xorg", f":{display}", "-config", str(config), "-noreset",
                                   "-nolisten", "unix", "-nolisten", "local", "-listen", "tcp", "-ac",
                                   "-logfile", str(args.output / "xorg.log")], stdout=xlog, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Owned Xorg failed; inspect xorg.log")
                try:
                    with socket.create_connection(("127.0.0.1", 6000 + display), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.05)
            else:
                raise RuntimeError("Owned Xorg did not become ready")
            env = dict(os.environ, DISPLAY=f"127.0.0.1:{display}", LIBGL_ALWAYS_SOFTWARE="1", LP_NUM_THREADS="2")
            command = [args.engine, "--path", str(args.project), "--rendering-method", "gl_compatibility",
                       "--audio-driver", "Dummy", "--resolution", "1920x1080", "--fixed-fps", str(args.render_fps),
                       "--script", args.script, "--", "--capture-directory=" + str(args.output.resolve())]
            if args.snapshots:
                if not args.script.endswith("application_route.gd"):
                    raise ValueError("Snapshot mode requires the route harness")
                command.append("--render-snapshots")
            with (args.output / "application.log").open("w") as log:
                result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=args.timeout)
            log_text = (args.output / "application.log").read_text(encoding="utf-8", errors="replace")
            marker = "ASTROMECHA_APPLICATION_RESULT " if args.script.endswith("application_route.gd") else args.marker
            records = [line.split(marker, 1)[1] for line in log_text.splitlines() if marker in line]
            payload = json.loads(records[0]) if len(records) == 1 else None
            errors = [line for line in log_text.splitlines() if "ERROR:" in line or "SCRIPT ERROR" in line or "Shader compilation failed" in line]
            pngs = []
            for path in sorted(args.output.glob("*.png")):
                header = path.read_bytes()[:24]
                valid = (len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n"
                         and struct.unpack(">II", header[16:24]) == (1920, 1080))
                pngs.append({"file": path.name, "valid_1920x1080": valid})
            passed = bool(result.returncode == 0 and not errors and payload
                          and payload.get("backend_3d") == "RapierPhysicsServer3D"
                          and payload.get("failures", 0) == 0 and len(pngs) >= 5
                          and all(row["valid_1920x1080"] for row in pngs))
            report = {"passed": passed, "returncode": result.returncode, "errors": errors,
                      "result": payload, "screenshots": pngs, "renderer": "host_software",
                      "rendering_mode": "snapshots" if args.snapshots else "continuous",
                      "owner_hardware_acceptance": False}
            (args.output / "render-qualification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"passed": passed, "errors": errors, "screenshots": pngs}), flush=True)
            return 0 if passed else 1
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
