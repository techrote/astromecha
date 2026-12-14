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

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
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

def observation_archive_coverage(result):
    samples=[s for b in result.get("instrumented_batches") or [] for s in b.get("payload",{}).get("samples",[])]
    start=(result.get("initial_state") or {}).get("physics_tick")
    end=(result.get("final_workload_state") or {}).get("physics_tick")
    first=min((s["tick"] for s in samples),default=None)
    last=max((s["tick"] for s in samples),default=None)
    result["observation_archive_coverage"]={"workload_start_tick":start,"workload_end_tick":end,
        "first_exported_physics_tick":first,"last_exported_physics_tick":last,"exported_physics_samples":len(samples),
        "start_bound_covered":None if start is None or first is None else first<=start,
        "end_bound_covered":None if end is None or last is None else last>=end,
        "end_ticks_not_covered":None if end is None or last is None else max(0,end-last),
        "engine_pending_buffer_count":None,
        "basis":"Bounds of already-exported immutable browser archive. Protocol chunk completeness does not prove engine-buffer completeness; unflushed rows are not directly observable. Clock/gap/drop analysis remains separate."}


def capture_observation(page, result, output):
    """Freeze read-only array references, then bound every protocol transfer.

    The game has already been paused by ordinary M input. A large one-shot
    serialization crashed Firefox after the completed spherical workload.
    Array entries are immutable observations; shallow copies retain a stable
    selection even while the bounded live archives append additional rows.
    """
    snapshot=page.evaluate_handle("""() => {
      const lab=window.gameplayLab || {};
      const small=v => v == null ? null : JSON.parse(JSON.stringify(v));
      const copy=v => Array.isArray(v) ? v.slice() : null;
      return {
        metadata:{capture_snapshot_browser_ms:performance.now(),
          capture_state:small(window.astromechaState),observation_clock:lab.clock || null,
          instrumented_browser_drops:window.astromechaLabBrowserDrops || 0,
           render_browser_drops:window.astromechaRenderBrowserDrops || 0,
          highrate_browser_metadata:small(window.astromechaLabMetadata),
          highrate_browser_drops:small(window.astromechaLabDrops)},
        arrays:{observation_samples:copy(lab.samples) || [],observation_events:copy(lab.events) || [],
          observation_frames:copy(lab.frames) || [],
          highrate_browser_events:copy(window.astromechaLabBrowserEvents),
          highrate_browser_frames:copy(window.astromechaLabFrames),
          highrate_browser_sync:copy(window.astromechaLabSync),
          instrumented_batches:copy(window.astromechaLabBatches),
           render_batches:copy(window.astromechaRenderBatches) || []}
      };
    }""")
    try:
        header=snapshot.evaluate("s => ({metadata:s.metadata,counts:Object.fromEntries(Object.entries(s.arrays).map(([k,v])=>[k,v===null?null:v.length]))})")
        metadata=header["metadata"]
        result["observation"]={"clock":metadata.pop("observation_clock"),"samples":[],"events":[],"frames":[]}
        result.update(metadata)
        receipt={"status":"IN_PROGRESS","method":"Atomic shallow read-only reference snapshot, bounded protocol slices while ordinary console pause is active",
                 "counts_expected":header["counts"],"counts_received":{},"chunk_limits":{"instrumented_batches":4,"render_batches":16,"other_streams":256},
                 "protocol_encoding":{"instrumented_batches":"bounded JSON text", "render_batches":"bounded JSON text", "other_streams":"unchanged structured protocol"}}
        result["observation_capture"]=receipt
        for key,total in header["counts"].items():
            target=[] if total is not None else None
            if key.startswith("observation_"):
                result["observation"][key.removeprefix("observation_")]=target
            else:
                result[key]=target
            receipt["counts_received"][key]=0 if total is not None else None
            if total is None:
                continue
            limit=4 if key=="instrumented_batches" else 16 if key=="render_batches" else 256
            for start in range(0,total,limit):
                end=min(start+limit,total)
                parameters={"key":key,"start":start,"end":end}
                if key in ("instrumented_batches", "render_batches"):
                    # These native payloads entered the archive through
                    # JSON.parse already. Preserve every row while avoiding
                    # Playwright's recursive per-property protocol expansion.
                    # Manual browser event objects retain their existing
                    # structured transfer (including undefined fields).
                    encoded=snapshot.evaluate("(s,p) => JSON.stringify(s.arrays[p.key].slice(p.start,p.end))",parameters)
                    chunk=json.loads(encoded)
                    if start == 0:
                        reference=snapshot.evaluate("(s,p) => s.arrays[p.key].slice(p.start,p.end)",parameters)
                        if chunk != reference:
                            raise RuntimeError("bounded JSON transport changed captured values for "+key)
                        receipt.setdefault("protocol_equivalence",{})[key]={"rows":len(chunk),"pass":True}
                else:
                    chunk=snapshot.evaluate("(s,p) => s.arrays[p.key].slice(p.start,p.end)",parameters)
                if len(chunk)!=end-start:
                    raise RuntimeError("snapshot chunk length mismatch for "+key)
                target.extend(chunk)
                receipt["counts_received"][key]=len(target)
            print("captured",key,total,"rows in bounded slices",flush=True)
            # Retain already recovered streams if a later transfer fails.
            write_json(output/"run.json",result)
        if receipt["counts_expected"]!=receipt["counts_received"]:
            raise RuntimeError("read-only snapshot completeness check failed")
        receipt["status"]="COMPLETE"
        receipt["completed_browser_ms"]=page.evaluate("performance.now()")
        observation_archive_coverage(result)
    except Exception:
        result.setdefault("observation_capture",{})["status"]="FAILED_OR_PARTIAL"
        observation_archive_coverage(result)
        raise
    finally:
        try:snapshot.dispose()
        except Exception:pass

class Pilot:
    def __init__(self, page, result, output, deadline):
        self.page, self.result, self.output = page, result, output
        self.deadline = deadline
        self.keys, self.buttons = set(), set()
        self.cursor = None
        self._journal_count = 0

    def journal(self, phase, kind, args):
        """Persist bounded host receipts even if a browser roundtrip hangs."""
        if self._journal_count >= 4096:
            return
        row = {"sequence": self._journal_count, "phase": phase, "action": kind,
               "args": repr(args)[:512], "host_monotonic_s": time.monotonic()}
        with (self.output / "ordinary-input-journal.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
        self._journal_count += 1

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
        # Host-only bookkeeping comes before clock/state calls. The retained
        # 66d Chromium job stalled here and its final run.json never survived.
        self.journal("before_browser_roundtrips", kind, args)
        p = self.page
        row = {"action":kind,"args":args,"start":self.clock(),"tick":self.state()["physics_tick"]}
        self.result["actions"].append(row)
        self.journal("before_input_dispatch", kind, args)
        try:
            if kind == "down":
                self.keys.add(args[0]); p.keyboard.down(args[0])
            elif kind == "up":
                p.keyboard.up(args[0]); self.keys.discard(args[0])
            elif kind == "press":
                p.keyboard.press(args[0])
            elif kind == "mouse_down":
                self.buttons.add(args[0]); p.mouse.down(button=args[0])
                if args[0]=="right" and self.result.get("binding_profile")=="candidate":
                    self.wait("astromechaState.camera && astromechaState.camera.orbit_input_active",8)
            elif kind == "mouse_up":
                p.mouse.up(button=args[0]); self.buttons.discard(args[0])
                if args[0]=="right" and self.result.get("binding_profile")=="candidate":
                    for attempt in range(3):
                        try:
                            self.wait("astromechaState.camera && !astromechaState.camera.orbit_input_active",3)
                            row["right_release_confirmed"]=True
                            row["right_release_retries"]=attempt
                            break
                        except Exception:
                            if attempt==2:raise
                            p.mouse.up(button="right")
            elif kind == "move":
                # Playwright absolute coordinates result in ordinary browser mouse
                # events; actual pointer-lock movementX/Y is retained separately.
                if self.cursor is None:
                    box = p.locator("#canvas").bounding_box()
                    self.cursor = [box["x"]+box["width"]/2,box["y"]+box["height"]/2]
                # Playwright exposes absolute screen points, not an unlimited
                # raw-relative device. Mission002 first footage proved Firefox
                # warps large captured paths and can lose mouseup outside view.
                # Keep ordinary pointer coordinates bounded; long orbit uses
                # explicit repeated strokes with independent-aim return motion.
                locked = p.evaluate("document.pointerLockElement===document.getElementById('canvas')")
                requested = [self.cursor[0]+args[0],self.cursor[1]+args[1]]
                requested = [max(60,min(p.viewport_size["width"]-60,requested[0])),
                             max(80,min(p.viewport_size["height"]-60,requested[1]))]
                row["bounded_pointer_clipping"]=[requested[i]-(self.cursor[i]+args[i]) for i in range(2)]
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
            self.journal("before_final_clock", kind, args)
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
        entry = {"name":name, "clock":self.clock(), "state":s,
                 "instrumented":self.latest_sample()}
        self.result["checkpoints"].append(entry)
        # One successfully observed checkpoint, never the growing full stream.
        # This survives external job cancellation or a later blocked browser.
        write_json(self.output/(name+"-checkpoint.json"), entry)
        print(name, s["physics_tick"], s["speed"], s["shots"], s["field"]["detached_cells"], flush=True)
        self.page.screenshot(path=str(self.output/(name+".png")), timeout=15000)

    def hold(self, key, ticks):
        if key in ("KeyE", "KeyD") and self.result.get("control_preset") == "esdf":
            return self.hold_throttle(key, ticks)
        self.action("down",key)
        try:
            self.ticks(ticks)
        finally:
            self.action("up",key)

    def hold_throttle(self, key, ticks):
        """Hold ordinary E/D against admitted physical ticks, then observe release.

        Browser event dispatch, observer publication and physics are different
        clocks. The old global-tick wait could end before the final key state
        was observed. Keep the original setpoint predicates, and additionally
        verify the exact admitted taps + physical-time adjustment, unclamped.
        """
        before = self.state()["propulsion_management"]
        receipt = before["adjustment"]
        count_key = "up_ticks" if key == "KeyE" else "down_ticks"
        direction = 1 if key == "KeyE" else -1
        self.action("down", key)
        try:
            self.wait("astromechaState.propulsion_management.adjustment.sequence > " + str(receipt["sequence"]) +
                      " && astromechaState.propulsion_management.adjustment.last_direction === " + str(direction) +
                      " && astromechaState.propulsion_management.adjustment." + count_key + " >= " + str(receipt[count_key] + ticks),
                      max(8, ticks / 60 * 8))
        finally:
            self.action("up", key)
        released = self.wait("astromechaState.propulsion_management.adjustment.held_axis === 0", 8)["propulsion_management"]
        a = released["adjustment"]
        expected_delta = .025 * ((a["up_taps"] - receipt["up_taps"]) - (a["down_taps"] - receipt["down_taps"])) + .35 * ((a["up_adjusting_s"] - receipt["up_adjusting_s"]) - (a["down_adjusting_s"] - receipt["down_adjusting_s"]))
        expected = max(0., min(1., before["setpoint"] + expected_delta))
        passed = abs(released["setpoint"] - expected) < .00001 and direction * (released["setpoint"] - before["setpoint"]) > .02
        self.result.setdefault("throttle_trials", []).append({"key": key, "requested_physical_ticks": ticks,
            "before": before, "after": released, "expected_setpoint": expected, "pass": passed})
        if not passed:
            raise AssertionError("Throttle adjustment disagrees with admitted ordinary input")

    def transverse_attitude(self):
        """Pilot finite yaw with a stopping lead instead of overshooting 90 degrees."""
        initial = self.state()
        if float(initial["target_hull_angle_deg"]) > 15:
            raise AssertionError("Transverse acquisition requires deliberate initial target alignment")
        self.action("down", "KeyA")
        try:
            for _ in range(180):
                state = self.state()
                rate = float(state["angular_speed"])
                # Healthy industrial angular authority from the retained
                # profile; this is a pilot planning estimate, never a force.
                stop_deg = math.degrees(rate * rate / (2 * .275) + rate * .22)
                if float(state["target_hull_angle_deg"]) + stop_deg >= 90:
                    break
                self.ticks(3)
            else:
                raise TimeoutError("Finite yaw failed to reach planned transverse release")
        finally:
            self.action("up", "KeyA")
        self.wait("astromechaState.angular_speed < .025", 30)
        for _ in range(5):
            error = 90 - float(self.state()["target_hull_angle_deg"])
            if abs(error) <= 5:
                break
            self.hold("KeyA" if error > 0 else "KeyG", max(3, min(12, int(abs(error) * .65))))
            self.wait("astromechaState.angular_speed < .025", 30)
        final = self.state()
        self.result.setdefault("transverse_trials", []).append({"initial": initial, "final": final,
            "planning_acceleration_rad_s2": .275, "planning_latency_s": .22})
        if not 85 <= float(final["target_hull_angle_deg"]) <= 95:
            raise AssertionError("Transverse attitude did not settle within five degrees")

    def lateral_recover(self, arrest=False):
        """Pilot actual radial motion using the existing finite lateral RCS."""
        initial = self.state()
        range_start = float(initial["target_center_range_m"])
        lateral_fraction = abs(float(initial["target_local_offset"][0])) / max(range_start, .001)
        tangent = float(initial["target_relative_tangential_speed_m_s"])
        radial_authority = .4 * lateral_fraction - tangent * tangent / max(range_start, .001)
        if radial_authority <= .04:
            raise AssertionError("Pilot must reorient or reduce tangential speed before radial correction")
        closing = float(initial["target_relative_radial_speed_m_s"])
        bound_s = min(35., 2.5 * (abs(closing) + 1.) / radial_authority + 4.)
        final_tick = int(initial["physics_tick"] + math.ceil(bound_s * 60))
        toward = "KeyF" if float(initial["target_local_offset"][0]) > 0 else "KeyS"
        away = "KeyS" if toward == "KeyF" else "KeyF"
        key = away if arrest else toward
        self.action("down", key)
        try:
            while True:
                state = self.state()
                radial = float(state["target_relative_radial_speed_m_s"])
                separation = float(state["target_center_range_m"])
                if (radial <= .10 if arrest else radial >= .35 and separation <= range_start - .30):
                    break
                if int(state["physics_tick"]) >= final_tick:
                    raise TimeoutError("Finite lateral correction exhausted its measured acceleration budget")
                self.ticks(6)
        finally:
            self.action("up", key)
        self.ticks(45)
        final = self.state()
        self.result.setdefault("lateral_recovery_trials", []).append({"kind": "arrest" if arrest else "reverse_and_recover",
            "initial": initial, "final": final, "ordinary_key": key,
            "estimated_radial_authority_m_s2": radial_authority, "physical_budget_s": bound_s})
        if arrest:
            if abs(float(final["target_relative_radial_speed_m_s"])) > .30:
                raise AssertionError("Opposite lateral burn did not control the inward approach")
        elif not (float(final["target_center_range_m"]) < range_start - .20 and float(final["target_relative_radial_speed_m_s"]) > .20):
            raise AssertionError("Inward lateral burn must reverse outward separation and recover range")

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
        # Firefox may report a capture-origin movement on the first synthetic
        # physical mouse event (observed +85px Y on the immutable reference).
        # Prime the ordinary event path, then measure a reversible small probe.
        # Preserve every warmup event and exclude it from timed scenario results.
        begin=self.clock()
        first=len(self.result["actions"])
        self.action("move",0,0)
        self.action("move",12,-6)
        self.action("move",-12,6)
        self.action("press","Backspace" if self.result.get("control_preset")=="esdf" else "KeyC")
        self.ticks(30)
        for row in self.result["actions"][first:]:row["purpose"]="capture_calibration"
        self.result.setdefault("capture_calibrations",[]).append({"start":begin,"end":self.clock(),
            "action_indices":[first,len(self.result["actions"])],"purpose":"Observed pointer-capture first-event bias priming; ordinary C restores aim before scenario input."})

    def setting(self, key, value):
        """Use the real paused flight console; bounds are read-only observation."""
        self.action("press","KeyM")
        self.wait("astromechaState.menu && astromechaState.paused")
        self.page.wait_for_function("window.astromechaState.menu_controls && Object.keys(window.astromechaState.menu_controls).length")
        scroll_trial = {"key": key, "attempts": []}
        self.result.setdefault("console_scroll_trials", []).append(scroll_trial)
        for attempt in range(24):
            state=self.state()
            controls=state["menu_controls"]
            if key not in controls:
                raise KeyError("setting not exposed by flight console: "+key)
            item=controls[key]
            canvas=self.page.evaluate("""() => {const c=document.getElementById('canvas');return {rect:c.getBoundingClientRect().toJSON(),width:c.width,height:c.height};}""")
            rect=canvas["rect"]
            measured_viewport=state.get("viewport") or (self.latest_sample() or {}).get("viewport")
            if not measured_viewport:
                raise RuntimeError("logical Godot viewport is unavailable for ordinary UI coordinate mapping")
            canvas["logical_viewport"]=measured_viewport
            scale_x,scale_y=rect["width"]/measured_viewport[0],rect["height"]/measured_viewport[1]
            def screen_rect(raw):
                return [rect["x"]+raw[0]*scale_x,rect["y"]+raw[1]*scale_y,raw[2]*scale_x,raw[3]*scale_y]
            x,y,w,h=screen_rect(item["rect"])
            clip=screen_rect(item.get("clip_rect",[0,0,measured_viewport[0],measured_viewport[1]]))
            if y>=clip[1]+8 and y+h<=clip[1]+clip[3]-8:
                break
            # Scroll on the observed scrollbar. The centre of the content may
            # contain a slider or dropdown that consumes wheel input itself.
            # Every interaction remains an ordinary browser mouse event.
            scrollbar = screen_rect(item["scrollbar_rect"]) if item.get("scrollbar_visible") else [clip[0]+clip[2]-6,clip[1],6,clip[3]]
            pointer = [scrollbar[0]+scrollbar[2]*.5, scrollbar[1]+scrollbar[3]*.5]
            wheel = min(360, max(80, abs(y+h*.5 - (clip[1]+clip[3]*.5))*.7))
            wheel *= 1 if y+h>clip[1]+clip[3]-8 else -1
            scroll_trial["attempts"].append({"control_rect_css": [x,y,w,h], "clip_rect_css": clip,
                "scrollbar_rect_css": scrollbar, "scrollbar_value": item.get("scrollbar_value"),
                "wheel_css": wheel, "pointer_css": pointer, "clock": self.clock()})
            self.page.mouse.move(*pointer)
            self.action("wheel",wheel)
            self.page.wait_for_timeout(240)
        else:
            scroll_trial["failure_state"] = self.state()
            self.page.screenshot(path=str(self.output/("console-scroll-failed-"+key+".png")),timeout=15000)
            raise RuntimeError("console setting could not be scrolled into view: "+key)
        interaction={"key":key,"requested":value,"observed_control":item,"applied_screen_rect":[x,y,w,h],"canvas_mapping":canvas,"clock":self.clock(),"attempts":[]}
        self.result.setdefault("setting_interactions",[]).append(interaction)
        kind=item["type"]
        if kind == "action" and item.get("action") == "arm_laboratory":
            # An observed visible button can explicitly reset a course. This
            # retains the real UI path; it does not call any in-game setter.
            generation=self.state().get("spawn_generation")
            self.action("click",x+w/2,y+h/2)
            self.wait("!astromechaState.menu && !astromechaState.paused",20)
            if item.get("action")=="arm_laboratory":
                self.wait("astromechaState.spawn_generation > "+str(generation)+" && astromechaState.arms && astromechaState.arms.course === "+json.dumps(item["value"]),30)
            interaction["completed_state"]=self.state()
            self.rearm()
            return
        elif kind in ("option","OptionButton"):
            options=item["options"]
            values=[o.get("value",o.get("id")) if isinstance(o,dict) else o for o in options]
            index=values.index(value)
            # Recorded Godot popup evidence: opening starts without a focused
            # row; Home does not focus row zero. The first Down focuses row0.
            # Preserve every failed selection and retry only ordinary input.
            predicate="astromechaState.settings["+json.dumps(key)+"] === "+json.dumps(value)
            if item["value"]==value:
                interaction["already_selected"]=True
            else:
                for attempt in range(3):
                    self.action("click",x+w/2,y+h/2)
                    for _ in range(index+1):
                        self.action("press","ArrowDown")
                        self.page.wait_for_timeout(120)
                    self.action("press","Enter")
                    try:
                        selected=self.wait(predicate,limit=5)
                        interaction["attempts"].append({"attempt":attempt+1,"observed":selected["settings"][key],"success":True,"clock":self.clock()})
                        break
                    except PlaywrightTimeoutError:
                        actual=self.state().get("settings",{}).get(key)
                        interaction["attempts"].append({"attempt":attempt+1,"observed":actual,"success":False,"clock":self.clock()})
                        self.checkpoint("setting-retry-"+key+"-"+str(attempt+1))
                else:
                    raise RuntimeError("ordinary popup selection did not reach "+key+"="+str(value)+"; observed "+str(actual))
        elif kind == "action" and key == "select_target":
            self.action("click",x+w/2,y+h/2)
            self.wait("Array.isArray(astromechaState.selected_target_position)",limit=10)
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
        if kind != "action":
            self.wait("Math.abs(Number(astromechaState.settings["+quoted+"])-Number("+expected+")) < .0001" if isinstance(value,(int,float)) and not isinstance(value,bool) else
                      "astromechaState.settings["+quoted+"] === "+expected,limit=8)
        self.checkpoint("setting-"+key+"-"+str(value).replace(".","_"))
        self.action("press","KeyM")
        self.wait("!astromechaState.menu && !astromechaState.paused")
        self.rearm()

    def aim_world(self, point):
        """Project a documented scenario point, then aim by real mouse input.

        Pointer-lock implementations can warp or coalesce a large single
        Playwright stroke, especially Firefox Standard under load. Close the
        loop on the exported requested cursor with small ordinary mouse moves.
        This never sets aim, pose, target or weapon state directly.
        """
        first = self.latest_sample()
        if not first:
            raise RuntimeError("world-point aiming requires read-only camera observation")
        sensitivity = float(self.state().get("settings", {}).get("mouse_sensitivity", 1))
        canvas = self.page.locator("#canvas").bounding_box()
        request = {"point": point, "sample_tick": first["tick"], "clock": self.clock(),
                   "corrections": [], "policy": "bounded closed-loop ordinary mouse motion"}
        self.result.setdefault("world_aim_requests", []).append(request)

        for attempt in range(10):
            sample = self.latest_sample()
            q = sample["camera_quaternion"]
            vector = [point[i] - sample["camera_position"][i] for i in range(3)]
            # Rotate world vector by inverse unit camera quaternion.
            x, y, z, w = -q[0], -q[1], -q[2], q[3]
            tx = 2 * (y * vector[2] - z * vector[1])
            ty = 2 * (z * vector[0] - x * vector[2])
            tz = 2 * (x * vector[1] - y * vector[0])
            local = [vector[0] + w * tx + y * tz - z * ty,
                     vector[1] + w * ty + z * tx - x * tz,
                     vector[2] + w * tz + x * ty - y * tx]
            if local[2] >= -.05:
                raise RuntimeError("requested world aim is behind the current independent view")
            viewport = sample["viewport"]
            focal = viewport[1] / (2 * math.tan(math.radians(sample["camera_fov_deg"]) / 2))
            desired = [viewport[0] / 2 + local[0] * focal / -local[2],
                       viewport[1] / 2 - local[1] * focal / -local[2]]
            current = sample.get("requested_cursor_screen") or sample["aim_screen"]
            if not all(.04 * viewport[i] <= desired[i] <= .96 * viewport[i] for i in range(2)):
                raise RuntimeError("requested world point outside reachable cursor area")
            error = [desired[i] - current[i] for i in range(2)]
            correction = {"attempt": attempt, "sample_tick": sample["tick"],
                          "projected_request": desired, "previous_cursor": current,
                          "error_px": error}
            request["corrections"].append(correction)
            if attempt == 0:
                # Preserve the historical review fields while adding the
                # closed-loop trace used to diagnose browser-specific motion.
                request["projected_request"] = desired
                request["previous_cursor"] = current
            if max(abs(error[0]), abs(error[1])) <= 3.0:
                request.update(converged=True, final_cursor=current,
                               final_projected_request=desired, attempts=attempt)
                return

            # Keep each requested game-space correction small. Large captured
            # Firefox paths were observed to warp; <=96 px steps remain ordinary
            # relative mouse motion and are independently observed after input.
            scale = min(1.0, 96.0 / max(abs(error[0]), abs(error[1]), 1e-9))
            self.action("move",
                        error[0] * scale / sensitivity * canvas["width"] / viewport[0],
                        error[1] * scale / sensitivity * canvas["height"] / viewport[1])
            self.ticks(2)

        sample = self.latest_sample()
        request.update(converged=False,
                       final_cursor=sample.get("requested_cursor_screen") or sample.get("aim_screen"),
                       attempts=10)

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
            elif op == "aim_world":
                self.aim_world(args)
            elif op == "aim_selected":
                self.aim_world(self.state()["selected_target_position"])
            elif op == "lateral_relative":
                # Read-only observed local geometry determines which ordinary
                # lateral key to hold; never set the ship position or velocity.
                direction,count=args
                local_x=float(self.state()["target_local_offset"][0])
                if abs(local_x)<.01: raise AssertionError("No lateral target geometry")
                toward="KeyF" if local_x>0 else "KeyS"
                away="KeyS" if local_x>0 else "KeyF"
                self.hold(toward if direction=="toward" else away,count)
            elif op == "transverse_attitude":
                self.transverse_attitude()
            elif op == "lateral_recover":
                self.lateral_recover()
            elif op == "lateral_arrest":
                self.lateral_recover(arrest=True)
            elif op == "orbit":
                dx,dy,segments,pause_ticks=args
                self.result.setdefault("orbital_strokes",[]).append({"requested_total_css_px":[dx,dy],"segments":segments,
                    "policy":"Bounded RMB strokes; release confirmed after each; ordinary independent-aim mouse return between strokes. Not one uninterrupted raw-relative drag.","clock":self.clock()})
                for _ in range(segments):
                    self.action("mouse_down","right")
                    try:
                        self.action("move",dx/segments,dy/segments)
                        self.ticks(pause_ticks)
                    finally:
                        self.action("mouse_up","right")
                    self.action("move",-dx/segments,-dy/segments)
                self.action("press","Backspace" if self.result.get("control_preset")=="esdf" else "KeyC")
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
                # Predicate and diagnostic state must describe the same sample.
                # The retained D failure recorded a later, passing state beside
                # an earlier failed Boolean because these were separate reads.
                observed=self.page.evaluate("() => ({passed:Boolean("+expression+"), state:window.astromechaState, browser_ms:performance.now()})")
                self.result.setdefault("checks",[]).append({"case":label,"pass":observed["passed"],"clock":self.clock(),
                    "state":observed["state"],"predicate_sample_browser_ms":observed["browser_ms"]})
                if not observed["passed"]:raise AssertionError(label)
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
                if op in ("down","press") and args and args[0]=="KeyF" and self.result.get("binding_profile")=="candidate":
                    self.wait("astromechaState.armed && astromechaState.camera && !astromechaState.camera.orbit_input_active",8)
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
    ap.add_argument("--control-preset",choices=["legacy","esdf"],default="legacy")
    ap.add_argument("--definitions",type=Path,default=Path(__file__).resolve().parents[3]/"tests/astromecha/gameplay_scenarios/initial.json")
    ap.add_argument("--instrumentation",choices=["true","false"],default="true")
    ap.add_argument("--sync-marker",choices=["true","false"],default="true")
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
    definitions = json.loads(args.definitions.read_text())
    scenario = definitions[args.scenario]
    r = {"schema":1,"source_requested":args.source,"export_run":args.export_run,"scenario":args.scenario,
         "definition":scenario,"status":"FAIL","console":[],"page_errors":[],"request_failures":[],
         "responses":[],"actions":[],"checkpoints":[],"cleanup_errors":[],"recording":args.record,
         "instrumentation_requested":args.instrumentation,"sync_marker_requested":args.sync_marker,
         "definitions_file":str(args.definitions),"binding_profile":args.binding_profile,"control_preset":args.control_preset,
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
                         "lab_sync":"1" if args.sync_marker=="true" else "0","controls":args.control_preset})
        url = "http://127.0.0.1:"+str(server.server_port)+"/index.html?"+query
        if args.render_profile:
            render_settings = {"render":args.render_profile,"measure":"1","telemetry":args.render_telemetry}
            if args.render_scale: render_settings["scale"]=args.render_scale
            url += "&" + urlencode(render_settings)
            r["render_requested"]=render_settings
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
                r["capture_acquisition_clock"]=p.clock()
                r["viewport"]=page.evaluate("""() => ({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,
                    canvas:document.getElementById('canvas').getBoundingClientRect().toJSON(),
                    visibility:document.visibilityState})""")
                p.rearm()
                p.deadline=time.monotonic()+args.max_wall
                r["initial_state"]=p.state()
                r["clock_start"]=p.clock()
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
                    r["render_window_start"]=page.evaluate("({ms:performance.now(),tick:astromechaState.physics_tick,engine_us:astromechaState.render_engine_us})")
                p.execute(scenario["actions"])
                if args.render_profile:
                    r["render_window_end"]=page.evaluate("({ms:performance.now(),tick:astromechaState.physics_tick,engine_us:astromechaState.render_engine_us})")
                p.checkpoint("99-final")
                r["status"]="SCRIPT_COMPLETE" if not r["page_errors"] and not r["request_failures"] and not any(x["status"]>=400 for x in r["responses"]) else "SCRIPT_COMPLETE_WITH_ERRORS"
            except Exception as exc:
                r["error"]=repr(exc);r["traceback"]=traceback.format_exc()
                try: p.checkpoint("failure")
                except Exception: pass
            finally:
                # A bounded cleanup allowance is for key release and ordinary
                # pause only; it does not extend the experimental workload.
                p.deadline=max(p.deadline,time.monotonic()+30)
                r["teardown_allowance_s"]=30
                p.cleanup()
                try:
                    r["last_state"]=p.state()
                    r["final_workload_state"]=r["last_state"]
                    r["clock_end"]=p.clock()
                    # The first campaign exposed a 20s+ unmeasured gameplay
                    # tail while separate large arrays crossed the protocol.
                    # Pause before one atomic shallow snapshot, then transfer
                    # bounded slices. Never serialize all high-rate rows at once.
                    try:
                        if not r["last_state"].get("menu"):
                            p.action("press","KeyM")
                            p.wait("astromechaState.menu && astromechaState.paused",20)
                        r["capture_pause_clock"]=p.clock()
                    except Exception as pause_error:
                        r["capture_pause_error"]=repr(pause_error)
                    r["gameplay_status_before_capture"]=r["status"]
                    capture_observation(page,r,args.output)
                except Exception as e:
                    r["observation_error"]=repr(e)
                    if r["status"].startswith("SCRIPT_COMPLETE"):
                        r["status"]="SCRIPT_COMPLETE_WITH_OBSERVATION_ERROR"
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
