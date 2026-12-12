"""Read-only observer + ordinary browser input; no game automation probes."""
import argparse
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
import traceback
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from qualify import Handler, verify_site, ready, observe, write_json

# Observe only: do not invoke game commands or replace the existing observer.
OBSERVE = """() => {
  const lab = window.gameplayLab = {samples:[], events:[], frames:[], clock:performance.now()};
  let lastState = null, previous = performance.now();
  function loop(t) {
    lab.frames.push({ms:t, dt:t-previous});
    previous = t;
    const s = window.astromechaState;
    if (s && s !== lastState) {
      lab.samples.push({ms:performance.now(), state:s});
      lastState = s;
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
  for (const type of ['keydown','keyup','mousemove','mousedown','mouseup','wheel','pointerlockchange','focus','blur','visibilitychange']) {
    document.addEventListener(type, e => lab.events.push({type, ms:performance.now(), key:e.code,
      dx:e.movementX,dy:e.movementY,button:e.button,deltaY:e.deltaY,trusted:e.isTrusted,
      locked:document.pointerLockElement===document.getElementById('canvas')}), true);
  }
}"""

class Pilot:
    def __init__(self, page, result, output, deadline):
        self.page, self.result, self.output = page, result, output
        self.deadline = deadline
        self.keys, self.buttons = set(), set()
        self.cursor = None

    def state(self):
        return self.page.evaluate("window.astromechaState")

    def clock(self):
        # Paired host/browser sample; half RTT is an estimate, not an exact sync bound.
        a = time.monotonic()
        t = self.page.evaluate("performance.now()")
        b = time.monotonic()
        return {"browser_ms":t, "host_monotonic_s":(a+b)/2, "roundtrip_ms":(b-a)*1000}

    def wait(self, expression, limit=90):
        remaining = min(limit, self.deadline-time.monotonic())
        if remaining <= 0:
            raise TimeoutError("scenario wall budget exhausted")
        self.page.wait_for_function("window.astromechaState && ("+expression+")", timeout=remaining*1000)
        return self.state()

    def ticks(self, count):
        return self.wait("astromechaState.physics_tick >= "+str(self.state()["physics_tick"]+count),
                         max(40, count/60*8))

    def action(self, kind, *args):
        if time.monotonic() >= self.deadline and kind not in ("up","mouse_up"):
            raise TimeoutError("scenario wall budget exhausted")
        p = self.page
        row = {"action":kind,"args":args,"start":self.clock(),"tick":self.state()["physics_tick"]}
        self.result["actions"].append(row)
        try:
            if kind == "down":
                self.keys.add(args[0]); p.keyboard.down(args[0])
            elif kind == "up":
                p.keyboard.up(args[0]); self.keys.discard(args[0])
            elif kind == "press":
                p.keyboard.press(args[0])
            elif kind == "mouse_down":
                self.buttons.add(args[0]); p.mouse.down(button=args[0])
            elif kind == "mouse_up":
                p.mouse.up(button=args[0]); self.buttons.discard(args[0])
            elif kind == "move":
                # Playwright absolute coordinates result in ordinary browser mouse
                # events; actual pointer-lock movementX/Y is retained separately.
                if self.cursor is None:
                    box = p.locator("#canvas").bounding_box()
                    self.cursor = [box["x"]+box["width"]/2,box["y"]+box["height"]/2]
                self.cursor = [max(10,min(p.viewport_size["width"]-10,self.cursor[0]+args[0])),
                               max(70,min(p.viewport_size["height"]-10,self.cursor[1]+args[1]))]
                p.mouse.move(*self.cursor,steps=3)
            elif kind == "wheel":
                p.mouse.wheel(0,args[0])
            else:
                raise ValueError(kind)
        finally:
            row["end"] = self.clock()

    def cleanup(self):
        for key in sorted(self.keys):
            try:
                self.action("up",key)
            except Exception as e:
                self.result["cleanup_errors"].append(repr(e))
        for button in sorted(self.buttons):
            try:
                self.action("mouse_up",button)
            except Exception as e:
                self.result["cleanup_errors"].append(repr(e))

    def checkpoint(self, name):
        s = self.state()
        self.result["checkpoints"].append({"name":name, "clock":self.clock(), "state":s})
        print(name, s["physics_tick"], s["speed"], s["shots"], s["field"]["detached_cells"], flush=True)
        self.page.screenshot(path=str(self.output/(name+".png")), timeout=15000)

    def hold(self, key, ticks):
        self.action("down",key)
        try:
            self.ticks(ticks)
        finally:
            self.action("up",key)

    def fire(self, ticks):
        self.action("mouse_down","left")
        try:
            self.ticks(ticks)
        finally:
            self.action("mouse_up","left")

    def execute(self, rows):
        for row in rows:
            op, *args = row
            if op == "checkpoint":
                self.checkpoint(*args)
            elif op == "ticks":
                self.ticks(*args)
            elif op == "hold":
                self.hold(*args)
            elif op == "fire":
                self.fire(*args)
            elif op == "wait":
                self.wait(*args)
            elif op == "burn":
                # Feedback-driven real main-engine input, not direct velocity.
                self.action("down","KeyW")
                try:
                    self.wait("astromechaState.speed >= "+str(args[0])+" && astromechaState.main_throttle > .9",90)
                finally:
                    self.action("up","KeyW")
            elif op == "brake":
                self.action("down","KeyB")
                try:
                    self.wait("astromechaState.speed < "+str(args[0])+" && astromechaState.brake",150)
                finally:
                    self.action("up","KeyB")
            else:
                self.action(op,*args)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--site",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--video",type=Path,required=True)
    ap.add_argument("--source",required=True)
    ap.add_argument("--export-run",required=True)
    ap.add_argument("--browser",choices=["chromium","firefox"],default="chromium")
    ap.add_argument("--scenario",required=True)
    ap.add_argument("--record",choices=["true","false"],default="true")
    ap.add_argument("--max-wall",type=int,default=900)
    ap.add_argument("--width",type=int,default=1280)
    ap.add_argument("--height",type=int,default=720)
    ap.add_argument("--expected-seed",type=int,default=1701)
    ap.add_argument("--render-profile",choices=["standard","fast","laboratory","shadows-off","half-scale","single-light","laboratory-batched","laboratory-vertex","laboratory-audio-off","diagnostic-hud-hidden","diagnostic-minimal","laboratory-nearest"])
    ap.add_argument("--render-scale",choices=["1","0.75","0.5","0.375","0.25"])
    ap.add_argument("--render-telemetry",choices=["off","low","high","normal"],default="normal")
    args = ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    args.video.mkdir(parents=True,exist_ok=True)
    definitions = json.loads((Path(__file__).resolve().parents[3]/"tests/astromecha/gameplay_scenarios/initial.json").read_text())
    scenario = definitions[args.scenario]
    r = {"schema":1,"source_requested":args.source,"export_run":args.export_run,"scenario":args.scenario,
         "definition":scenario,"status":"FAIL","console":[],"page_errors":[],"request_failures":[],
         "responses":[],"actions":[],"checkpoints":[],"cleanup_errors":[],"recording":args.record,
         "environment":{"platform":platform.platform(),"cpu_count":os.cpu_count(),
                        "cpuinfo":Path("/proc/cpuinfo").read_text().splitlines()[:8],
                        "meminfo":Path("/proc/meminfo").read_text().splitlines()[:4],
                        "playwright":__import__("importlib.metadata",fromlist=["version"]).version("playwright"),
                        "laboratory_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                        "laboratory_tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],text=True).strip()}}
    server = None
    try:
        manifest = verify_site(args.site)
        r["source"] = manifest["source"]
        if manifest["source"]["commit"] != args.source:
            raise RuntimeError("wrong application commit")
        server = ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(args.site)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url = "http://127.0.0.1:"+str(server.server_port)+"/index.html"
        if args.render_profile:
            from urllib.parse import urlencode
            settings = {"render":args.render_profile,"measure":"1","telemetry":args.render_telemetry}
            if args.render_scale: settings["scale"]=args.render_scale
            url += "?" + urlencode(settings)
            r["render_requested"]=settings
        with sync_playwright() as pw:
            if args.browser=="chromium":
                browser=pw.chromium.launch(headless=False,args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-dev-shm-usage"])
            else:
                browser=pw.firefox.launch(headless=False,firefox_user_prefs={"webgl.force-enabled":True})
            r["environment"].update(browser=args.browser,browser_version=browser.version)
            opts={"viewport":{"width":args.width,"height":args.height},"device_scale_factor":1}
            if args.record=="true":
                opts.update(record_video_dir=str(args.video),record_video_size={"width":args.width,"height":args.height})
            r["context_created_monotonic_s"]=time.monotonic()
            context=browser.new_context(**opts)
            if args.render_profile:
                context.add_init_script("""(() => {
                  const original = HTMLCanvasElement.prototype.getContext;
                  HTMLCanvasElement.prototype.getContext = function(...args) {
                    const gl = original.apply(this,args);
                    if (gl && this.id === "canvas" && ["webgl","webgl2","experimental-webgl"].includes(args[0])) {
                      try {
                        const ext=gl.getExtension("WEBGL_debug_renderer_info");
                        window.astromechaRenderContextInfo = () => ({
                          version:gl.getParameter(gl.VERSION), renderer:gl.getParameter(gl.RENDERER),
                          unmasked:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null,
                          vendor:ext?gl.getParameter(ext.UNMASKED_VENDOR_WEBGL):null,
                          width:gl.drawingBufferWidth,height:gl.drawingBufferHeight,
                          user_agent:navigator.userAgent
                        });
                      } catch(e) { window.astromechaRenderContextError=String(e); }
                      HTMLCanvasElement.prototype.getContext = original;
                    }
                    return gl;
                  };
                })()""")
            page=context.new_page()
            video=page.video
            r["page_created_monotonic_s"]=time.monotonic()
            observe(page,r)
            p=Pilot(page,r,args.output,time.monotonic()+args.max_wall+240)
            try:
                r["cold_start_ms"]=ready(page,url)
                s=p.state()
                if s["scene"]!="res://scenes/astromecha/asteroid_run.tscn" or s["rapier"]!="0.36.1" or page.evaluate("astromechaBuild.commit")!=args.source:
                    raise RuntimeError("incorrect actual application identity")
                page.evaluate(OBSERVE)
                r["clock_start"]=p.clock()
                r["viewport"]=page.evaluate("""() => ({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,
                    canvas:document.getElementById('canvas').getBoundingClientRect().toJSON(),
                    visibility:document.visibilityState})""")
                page.locator("#canvas").click()
                page.wait_for_function("document.pointerLockElement===document.getElementById('canvas')",timeout=20000)
                p.wait("astromechaState.armed && astromechaState.mouse_captured")
                p.deadline=time.monotonic()+args.max_wall
                r["initial_state"]=p.state()
                if r["initial_state"]["field"]["seed"]!=args.expected_seed:
                    raise RuntimeError("ordinary field seed differs from requested observed seed")
                p.checkpoint("00-initial")
                if args.render_profile:
                    observed=p.state().get("render_lab",{})
                    if observed.get("profile")!=args.render_profile or not observed.get("measuring"):
                        raise RuntimeError("requested rendering profile not active: "+repr(observed))
                    expected_scale=float(args.render_scale) if args.render_scale else (.5 if args.render_profile.startswith(("laboratory","diagnostic-")) or args.render_profile=="half-scale" else .75 if args.render_profile=="fast" else 1.)
                    if args.render_profile == "laboratory-batched":
                        batch=observed.get("batching",{})
                        if not batch.get("requested") or batch.get("sources",0)<=batch.get("batches",0) or batch.get("triangles",0)<=0:
                            raise RuntimeError(f"Placeholder batch not active: {batch}")
                    if args.render_profile == "laboratory-vertex" and not observed.get("vertex_lighting"):
                        raise RuntimeError("Vertex lighting not active")
                    if args.render_profile == "laboratory-audio-off" and observed.get("audio_synthesis") is not False:
                        raise RuntimeError("Audio synthesis not disabled")
                    if args.render_profile.startswith("diagnostic-") and (not observed.get("diagnostic_only") or observed.get("hud_visible")):
                        raise RuntimeError("Diagnostic HUD not hidden")
                    if args.render_profile == "diagnostic-minimal" and observed.get("world_visible"):
                        raise RuntimeError("Diagnostic world not hidden")
                    if abs(observed.get("scale_readback",-1)-expected_scale)>1e-5:
                        raise RuntimeError("viewport scale readback mismatch")
                    if observed.get("physics_hz")!=60:
                        raise RuntimeError("physics rate changed")
                    r["render_initial"]=observed
                    r["render_context"]=page.evaluate("window.astromechaRenderContextInfo ? window.astromechaRenderContextInfo() : null")
                    r["render_window_start"]=page.evaluate("({ms:performance.now(),tick:astromechaState.physics_tick})")
                p.execute(scenario["actions"])
                if args.render_profile:
                    r["render_window_end"]=page.evaluate("({ms:performance.now(),tick:astromechaState.physics_tick})")
                p.checkpoint("99-final")
                r["status"]="SCRIPT_COMPLETE" if not r["page_errors"] and not r["request_failures"] and not any(x["status"]>=400 for x in r["responses"]) else "SCRIPT_COMPLETE_WITH_ERRORS"
            except Exception as exc:
                r["error"]=repr(exc);r["traceback"]=traceback.format_exc()
                try: p.checkpoint("failure")
                except Exception: pass
            finally:
                p.cleanup()
                try:
                    r["last_state"]=p.state()
                    r["clock_end"]=p.clock()
                    r["observation"]=page.evaluate("window.gameplayLab")
                    r["instrumented_batches"]=page.evaluate("window.astromechaLabBatches || null")
                    r["instrumented_browser_drops"]=page.evaluate("window.astromechaLabBrowserDrops || 0")
                    if args.render_profile:
                        r["render_batches"]=page.evaluate("window.astromechaRenderBatches || []")
                        r["render_browser_drops"]=page.evaluate("window.astromechaRenderBrowserDrops || 0")
                except Exception as e:
                    r["observation_error"]=repr(e)
                # Always write evidence before closing the recorder.
                write_json(args.output/"run.json",r)
                try:
                    context.close()
                    if video:
                        video.save_as(str(args.video/"gameplay.webm"))
                        original=Path(video.path())
                        if original.exists() and original.name!="gameplay.webm":
                            original.unlink()
                except Exception as e:
                    r["video_error"]=repr(e)
                    r["status"]="FAIL"
                finally:
                    browser.close()
        verify_site(args.site)
    except Exception as exc:
        r["error"]=repr(exc);r["traceback"]=traceback.format_exc();r["status"]="FAIL"
    finally:
        if server:server.shutdown()
        write_json(args.output/"run.json",r)
    return 0 if r["status"]=="SCRIPT_COMPLETE" else 1

if __name__=="__main__":
    raise SystemExit(main())
