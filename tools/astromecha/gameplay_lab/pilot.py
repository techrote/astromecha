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
from urllib.parse import urlencode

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

    def latest_sample(self):
        """Read the newest exported physical sample; never call game setters."""
        return self.page.evaluate("""() => {
            const b=window.astromechaLabBatches || [];
            for(let i=b.length-1;i>=0;i--) {
                const s=b[i].payload.samples || [];
                if(s.length)return s[s.length-1];
            }
            return null;
        }""")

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
                # Pointer capture represents an unlimited physical mouse surface.
                # Clamping requested absolute coordinates to viewport edges had
                # silently clipped long orbital displacements in Mission 001.
                locked = p.evaluate("document.pointerLockElement===document.getElementById('canvas')")
                requested = [self.cursor[0]+args[0],self.cursor[1]+args[1]]
                if not locked:
                    requested = [max(10,min(p.viewport_size["width"]-10,requested[0])),
                                 max(10,min(p.viewport_size["height"]-10,requested[1]))]
                if any(abs(x)>100000 for x in requested):
                    raise ValueError("bounded ordinary pointer trajectory exceeded")
                self.cursor = requested
                row["pointer_locked_before"] = locked
                row["requested_absolute_px"] = self.cursor.copy()
                p.mouse.move(*self.cursor,steps=3)
            elif kind == "wheel":
                p.mouse.wheel(0,args[0])
            elif kind == "click":
                p.mouse.click(*args)
                self.cursor = list(args[:2])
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
        self.result["checkpoints"].append({"name":name, "clock":self.clock(), "state":s,
                                           "instrumented":self.latest_sample()})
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

    def rearm(self):
        if not self.page.evaluate("document.pointerLockElement===document.getElementById('canvas')"):
            box=self.page.locator("#canvas").bounding_box()
            self.page.locator("#canvas").click()
            self.cursor=[box["x"]+box["width"]/2,box["y"]+box["height"]/2]
            self.page.wait_for_function("document.pointerLockElement===document.getElementById('canvas')",timeout=20000)
        self.wait("astromechaState.armed && astromechaState.mouse_captured")

    def setting(self, key, value):
        """Use the real paused flight console; bounds are read-only observation."""
        self.action("press","KeyM")
        self.wait("astromechaState.menu && astromechaState.paused")
        self.page.wait_for_function("window.astromechaState.menu_controls && Object.keys(window.astromechaState.menu_controls).length")
        for attempt in range(24):
            state=self.state()
            controls=state["menu_controls"]
            if key not in controls:
                raise KeyError("setting not exposed by flight console: "+key)
            item=controls[key]
            canvas=self.page.evaluate("""() => {const c=document.getElementById('canvas');return {rect:c.getBoundingClientRect().toJSON(),width:c.width,height:c.height};}""")
            rect=canvas["rect"]
            scale_x,scale_y=rect["width"]/canvas["width"],rect["height"]/canvas["height"]
            def screen_rect(raw):
                return [rect["x"]+raw[0]*scale_x,rect["y"]+raw[1]*scale_y,raw[2]*scale_x,raw[3]*scale_y]
            x,y,w,h=screen_rect(item["rect"])
            clip=screen_rect(item.get("clip_rect",[0,0,canvas["width"],canvas["height"]]))
            if y>=clip[1]+8 and y+h<=clip[1]+clip[3]-8:
                break
            # Ordinary scroll within the actual console, not a game-state call.
            self.page.mouse.move(clip[0]+clip[2]*.5,clip[1]+clip[3]*.5)
            self.action("wheel",360 if y+h>clip[1]+clip[3]-8 else -360)
            self.page.wait_for_timeout(240)
        else:
            raise RuntimeError("console setting could not be scrolled into view: "+key)
        self.result.setdefault("setting_interactions",[]).append({"key":key,"requested":value,"observed_control":item,"applied_screen_rect":[x,y,w,h],"canvas_mapping":canvas,"clock":self.clock()})
        kind=item["type"]
        if kind in ("option","OptionButton"):
            options=item["options"]
            values=[o.get("value",o.get("id")) if isinstance(o,dict) else o for o in options]
            index=values.index(value)
            self.action("click",x+w/2,y+h/2)
            self.action("press","Home")
            for _ in range(index):self.action("press","ArrowDown")
            self.action("press","Enter")
        elif kind in ("toggle","CheckButton","CheckBox"):
            if bool(item["value"])!=bool(value):self.action("click",x+w/2,y+h/2)
        elif kind in ("range","slider","HSlider"):
            # Keyboard range navigation gives exact step values and does not
            # depend on guessed theme-specific slider grabber widths.
            minimum=float(item["min"]);step=float(item["step"])
            count=round((float(value)-minimum)/step)
            if not 0<=count<=500:raise ValueError("range step limit exceeded")
            self.action("click",x+w/2,y+h/2)
            self.action("press","Home")
            for _ in range(count):self.action("press","ArrowRight")
        else:
            raise ValueError("unsupported visible console widget: "+kind)
        quoted=json.dumps(key)
        expected=json.dumps(value)
        self.wait("Math.abs(Number(astromechaState.settings["+quoted+"])-Number("+expected+")) < .0001" if isinstance(value,(int,float)) and not isinstance(value,bool) else
                  "astromechaState.settings["+quoted+"] === "+expected)
        self.checkpoint("setting-"+key+"-"+str(value).replace(".","_"))
        self.action("press","KeyM")
        self.wait("!astromechaState.menu && !astromechaState.paused")
        self.rearm()

    def execute(self, rows):
        for row in rows:
            op, *args = row
            bindings={"@align":"KeyF","@tool":"KeyG"} if self.result.get("binding_profile")=="candidate" else {"@align":"KeyG","@tool":"KeyF"}
            args=[bindings.get(a,a) if isinstance(a,str) else a for a in args]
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
            elif op == "setting":
                self.setting(*args)
            elif op == "orbit":
                dx,dy,segments,pause_ticks=args
                self.action("mouse_down","right")
                try:
                    for _ in range(segments):
                        self.action("move",dx/segments,dy/segments)
                        self.ticks(pause_ticks)
                finally:
                    self.action("mouse_up","right")
            elif op == "pause_resume":
                self.action("press","KeyM")
                self.wait("astromechaState.menu && astromechaState.paused")
                self.checkpoint("menu-paused")
                self.action("press","KeyM")
                self.wait("!astromechaState.menu && !astromechaState.paused")
                self.rearm()
            elif op == "focus_cycle":
                # Actual browser tab activation; ordinary focus lifecycle only.
                self.cleanup()
                auxiliary=self.page.context.new_page()
                auxiliary.bring_to_front()
                self.page.wait_for_timeout(600)
                self.page.bring_to_front()
                auxiliary.close()
                self.wait("!astromechaState.armed || astromechaState.menu",20)
                self.checkpoint("focus-return")
                if self.state()["menu"]:
                    self.action("press","KeyM")
                    self.wait("!astromechaState.menu")
                self.rearm()
            elif op == "check":
                expression,label=args
                observed=self.page.evaluate("Boolean("+expression+")")
                self.result.setdefault("checks",[]).append({"case":label,"pass":observed,"clock":self.clock(),"state":self.state()})
                if not observed:raise AssertionError(label)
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
    ap.add_argument("--binding-profile",choices=["reference","candidate"],default="reference")
    ap.add_argument("--definitions",type=Path,default=Path(__file__).resolve().parents[3]/"tests/astromecha/gameplay_scenarios/initial.json")
    ap.add_argument("--instrumentation",choices=["true","false"],default="true")
    ap.add_argument("--sync-marker",choices=["true","false"],default="true")
    ap.add_argument("--record",choices=["true","false"],default="true")
    ap.add_argument("--max-wall",type=int,default=900)
    ap.add_argument("--width",type=int,default=1280)
    ap.add_argument("--height",type=int,default=720)
    ap.add_argument("--expected-seed",type=int,default=1701)
    args = ap.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    args.video.mkdir(parents=True,exist_ok=True)
    definitions = json.loads(args.definitions.read_text())
    scenario = definitions[args.scenario]
    r = {"schema":1,"source_requested":args.source,"export_run":args.export_run,"scenario":args.scenario,
         "definition":scenario,"status":"FAIL","console":[],"page_errors":[],"request_failures":[],
         "responses":[],"actions":[],"checkpoints":[],"cleanup_errors":[],"recording":args.record,
         "instrumentation_requested":args.instrumentation,"sync_marker_requested":args.sync_marker,
         "definitions_file":str(args.definitions),"binding_profile":args.binding_profile,
         "environment":{"platform":platform.platform(),"host":platform.node(),"cpu_count":os.cpu_count(),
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
        query=urlencode({"lab":"1" if args.instrumentation=="true" else "0",
                         "lab_sync":"1" if args.sync_marker=="true" else "0"})
        url = "http://127.0.0.1:"+str(server.server_port)+"/index.html?"+query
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
                p.rearm()
                p.deadline=time.monotonic()+args.max_wall
                r["initial_state"]=p.state()
                if r["initial_state"]["field"]["seed"]!=args.expected_seed:
                    raise RuntimeError("ordinary field seed differs from requested observed seed")
                p.checkpoint("00-initial")
                p.execute(scenario["actions"])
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
                    r["highrate_browser_events"]=page.evaluate("window.astromechaLabBrowserEvents || null")
                    r["highrate_browser_frames"]=page.evaluate("window.astromechaLabFrames || null")
                    r["highrate_browser_sync"]=page.evaluate("window.astromechaLabSync || null")
                    r["highrate_browser_metadata"]=page.evaluate("window.astromechaLabMetadata || null")
                    r["highrate_browser_drops"]=page.evaluate("window.astromechaLabDrops || null")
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
