"""Run actual exported ASTROMECHA in Firefox and Chromium, without COOP/COEP.

The shared in-game probes are separate from ordinary browser input. This is an
initial gate, not an assertion that all cross-platform physical cases are covered.
"""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
import traceback

from playwright.sync_api import sync_playwright

class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm"}
    def log_message(self, *args):
        pass

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def verify_site(site):
    manifest = read_json(site / "MANIFEST.json")
    for name, entry in manifest["files"].items():
        path = site / name
        if path.stat().st_size != entry["bytes"] or digest(path) != entry["sha256"]:
            raise RuntimeError("Payload custody failure: " + name)
    return manifest

def observe(page, result):
    page.on("console", lambda message: result["console"].append({"type": message.type, "text": message.text}))
    page.on("pageerror", lambda error: result["page_errors"].append(str(error)))
    page.on("requestfailed", lambda request: result["request_failures"].append({"url": request.url, "failure": request.failure}))
    page.on("response", lambda response: result["responses"].append({"url": response.url, "status": response.status}))

def ready(page, url):
    start = time.monotonic()
    page.goto(url, wait_until="domcontentloaded", timeout=90000)
    page.locator("#play").wait_for(state="visible", timeout=90000)
    page.locator("#play").click(timeout=90000)
    page.wait_for_function("window.astromechaState && window.astromechaState.backend === 'RapierPhysicsServer3D'", timeout=180000)
    return (time.monotonic() - start) * 1000

def state(page):
    return page.evaluate("window.astromechaState")

def expect_state(page, expression, timeout=30000):
    page.wait_for_function("window.astromechaState && (" + expression + ")", timeout=timeout)
    return state(page)

def check(result, label, passed, measured=None):
    result["checks"].append({"case": label, "pass": bool(passed), "measured": measured})
    if not passed:
        raise AssertionError(label + ": " + repr(measured))

def shell_geometry(page, result, label):
    # DOM visibility alone can accept an off-screen control. Require the entire
    # toolbar and canvas to fit the window without implicit Playwright scrolling.
    script = """() => {
        const header = document.querySelector('header').getBoundingClientRect();
        const canvas = document.querySelector('canvas');
        const rect = canvas.getBoundingClientRect();
        const scale = window.devicePixelRatio || 1;
        const controls = [...document.querySelectorAll('header button, header a:not([hidden])')];
        const visible = controls.every(control => {
            const r = control.getBoundingClientRect();
            const x = r.left + r.width/2, y = r.top + r.height/2;
            return r.width > 0 && r.height > 0 && r.top >= -1 && r.left >= -1 &&
                r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1 &&
                control.contains(document.elementFromPoint(x,y));
        });
        return {ok: visible && header.top >= -1 && rect.top >= header.bottom - 1 &&
            rect.bottom <= innerHeight + 1 && rect.right <= innerWidth + 1 &&
            rect.height > 100 && rect.width > 100 && Math.abs(scrollY) < 1 &&
            Math.abs(canvas.width - rect.width * scale) <= 1 &&
            Math.abs(canvas.height - rect.height * scale) <= 1,
            viewport: [innerWidth, innerHeight], backing: [canvas.width, canvas.height],
            toolbar: [header.top, header.bottom], canvas: [rect.top, rect.bottom],
            scroll: scrollY, visible, fullscreen: Boolean(document.fullscreenElement)};
    }"""
    page.wait_for_function("(" + script + ")().ok", timeout=15000)
    measured = page.evaluate(script)
    check(result, label, measured["ok"], measured)

def marker(result, name):
    matches = []
    for row in result["console"]:
        if name + " " in row["text"]:
            raw = row["text"].split(name + " ", 1)[1]
            try:
                matches.append(json.loads(raw))
            except json.JSONDecodeError:
                pass
    return matches[-1] if matches else None

def wait_marker(page, result, name, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = marker(result, name)
        if value is not None:
            return value
        page.wait_for_timeout(200)
    raise RuntimeError("No runtime result: " + name)

def ticks(page, count):
    target = state(page)["physics_tick"] + count
    return expect_state(page, "window.astromechaState.physics_tick >= " + str(target), 90000)

def ordinary(browser, url, output, commit):
    context = browser.new_context(viewport={"width": 1280, "height": 720}, accept_downloads=True)
    page = context.new_page()
    result = {"kind": "ordinary_browser_input", "checks": [], "console": [], "page_errors": [],
              "request_failures": [], "responses": [], "status": "FAIL"}
    observe(page, result)
    try:
        result["cold_start_ms"] = ready(page, url)
        s = state(page)
        check(result, "actual ordinary main scene / backend / version",
              s["scene"] == "res://scenes/astromecha/asteroid_run.tscn" and s["rapier"] == "0.36.1"
              and s["backend"] == "RapierPhysicsServer3D" and s["engine"].startswith("4.7.2"), s)
        check(result, "non-isolated ordinary static hosting", page.evaluate("!crossOriginIsolated"))
        check(result, "displayed immutable identity", page.evaluate("astromechaBuild.commit") == commit)
        check(result, "curated field and centered comfort defaults",
              s["field"]["asteroids"] >= 14 and s["starfield"] is False and s["follow_hull"] is False and s["centered"] > .98, s)
        shell_geometry(page, result, "visible toolbar and correctly sized canvas after startup")
        canvas = page.locator("#canvas")
        canvas.click()
        page.wait_for_function("document.pointerLockElement === document.getElementById('canvas')", timeout=20000)
        expect_state(page, "window.astromechaState.armed && window.astromechaState.mouse_captured")
        check(result, "browser pointer capture", True)
        page.keyboard.press("Digit1")
        expect_state(page, "window.astromechaState.mode === 'manual'")
        audio_before = state(page)["audio_position"]
        page.keyboard.down("KeyW")
        s = expect_state(page, "window.astromechaState.speed > 1 && window.astromechaState.main_throttle > .99", 60000)
        page.keyboard.up("KeyW")
        check(result, "physical W propulsion", s["velocity"][2] < -1, s)
        audio_state = expect_state(page, "window.astromechaState.audio_sample_active && Math.abs(window.astromechaState.audio_position-" + str(audio_before) + ") > 0.02", 20000)
        check(result, "WebAudio machinery sample playback position actually advances after Play",
              audio_state["audio_sample_active"] and abs(audio_state["audio_position"] - audio_before) > .02,
              {"before": audio_before, "after": audio_state["audio_position"]})
        ticks(page, 90)
        coast = state(page)["speed"]
        s = ticks(page, 90)
        check(result, "manual unpowered inertia", abs(s["speed"] - coast) < .015, {"before": coast, "after": s["speed"]})
        page.keyboard.down("KeyB")
        s = expect_state(page, "window.astromechaState.speed < .16 && window.astromechaState.brake", 120000)
        page.keyboard.up("KeyB")
        check(result, "physical finite braking", s["speed"] < .16, s["speed"])
        page.keyboard.press("Digit2")
        expect_state(page, "window.astromechaState.mode === 'assisted'")
        check(result, "assisted mode accessible", True)
        # A real mouse button event must reach the mounted tool. The shared
        # physical probe independently asserts targeted detachment and recoil.
        before_shots = state(page)["shots"]
        page.mouse.down(button="left")
        try:
            s = expect_state(page, "window.astromechaState.shots > " + str(before_shots), 30000)
        finally:
            page.mouse.up(button="left")
        check(result, "actual browser LMB fires mounted tool", s["shots"] > before_shots, s)
        check(result, "actual browser LMB detaches physical asteroid material", s["field"]["fragment_count"] > 0 and s["field"]["detached_mass_kg"] > 0, s["field"])
        check(result, "mounted shot drives Web impact audio", s["audio_shot_count"] > 0, s["audio_shot_count"])
        page.mouse.wheel(0, -120)
        expect_state(page, "window.astromechaState.camera_distance < 24")
        check(result, "mouse wheel changes camera zoom", True, state(page)["camera_distance"])
        # The concurrent development revision deliberately decouples mouse aim
        # from the hull and camera; test actual pointer motion and its isolation.
        page.keyboard.press("KeyC")
        ticks(page, 30)
        before = state(page)
        page.mouse.move(650, 355)
        page.mouse.move(670, 350, steps=3)
        cursor_changed = "window.astromechaState.aim_cursor.some((v,i)=>Math.abs(v-" + str(before["aim_cursor"]) + "[i])>0.001)"
        s = expect_state(page, cursor_changed, 20000)
        check(result, "relative mouse moves independent aim cursor", True, {"before": before["aim_cursor"], "after": s["aim_cursor"]})
        check(result, "mouse aim preserves independent camera orientation",
              max(abs(a-b) for a,b in zip(before["camera_forward"], s["camera_forward"])) < .015,
              {"before": before["camera_forward"], "after": s["camera_forward"]})
        # Deliberate arrow input must physically rotate the hull.
        before = state(page)
        page.keyboard.down("ArrowLeft")
        try:
            s = expect_state(page, "window.astromechaState.angular_speed > 0.015", 30000)
        finally:
            page.keyboard.up("ArrowLeft")
        check(result, "explicit hull rotation uses physical actuators", s["angular_speed"] > .015, s["angular_speed"])
        page.keyboard.press("KeyC")
        # Exercise settings and capture through unreserved browser-safe keys.
        page.keyboard.press("KeyM")
        expect_state(page, "window.astromechaState.paused && window.astromechaState.menu")
        check(result, "settings pause", True)
        page.keyboard.press("KeyM")
        expect_state(page, "!window.astromechaState.paused && !window.astromechaState.menu")
        if not page.evaluate("document.pointerLockElement === document.getElementById('canvas')"):
            canvas.click()
            page.wait_for_function("document.pointerLockElement === document.getElementById('canvas')", timeout=20000)
        expect_state(page, "window.astromechaState.armed")
        check(result, "settings resume and rearm", True)
        page.keyboard.press("KeyP")
        expect_state(page, "window.astromechaState.capturing")
        ticks(page, 120)
        page.keyboard.press("KeyP")
        expect_state(page, "!window.astromechaState.capturing && window.astromechaState.capture_status === 'SAVED'")
        page.keyboard.press("KeyM")
        expect_state(page, "window.astromechaState.paused")
        shell_geometry(page, result, "download links remain visible with canvas resized to available area")
        page.set_viewport_size({"width": 1600, "height": 900})
        shell_geometry(page, result, "desktop window resize keeps toolbar visible and canvas fitted")
        page.set_viewport_size({"width": 1280, "height": 720})
        shell_geometry(page, result, "desktop window resize restoration")
        page.locator("#fullscreen").click()
        page.wait_for_function("Boolean(document.fullscreenElement)", timeout=15000)
        shell_geometry(page, result, "actual fullscreen retains accessible toolbar")
        page.locator("#fullscreen").click()
        page.wait_for_function("!document.fullscreenElement", timeout=15000)
        shell_geometry(page, result, "fullscreen exit restores fitted window")
        for name in ("json", "csv"):
            link = page.locator("#" + name)
            with page.expect_download(timeout=30000) as event:
                link.click()
            event.value.save_as(str(output / ("capture." + name)))
        capture = read_json(output / "capture.json")
        check(result, "downloaded JSON and CSV capture custody",
              capture["source"]["commit"] == commit and capture["backend"] == "RapierPhysicsServer3D"
              and capture.get("rapier_version") == "0.36.1" and capture["sample_count"] > 0
              and (output / "capture.csv").stat().st_size > 100, capture)
        # Clicking a real browser toolbar download must restore keyboard focus.
        page.wait_for_function("document.activeElement === document.getElementById('canvas')", timeout=15000)
        check(result, "download toolbar returns canvas keyboard focus", True)
        page.keyboard.press("KeyM")
        expect_state(page, "!window.astromechaState.paused")
        canvas.click()
        page.wait_for_function("document.pointerLockElement === document.getElementById('canvas')", timeout=20000)
        expect_state(page, "window.astromechaState.armed && window.astromechaState.mouse_captured")
        # Use a real tab switch; sample the original page only after returning
        # because a hidden tab may suspend rendering/telemetry.
        other = context.new_page()
        other.bring_to_front()
        other.wait_for_timeout(750)
        page.bring_to_front()
        other.close()
        s = expect_state(page, "window.astromechaState.paused && !window.astromechaState.armed", 15000)
        check(result, "browser focus loss pauses simulation and disarms input", True, s)
        page.locator("#focus").click()
        page.keyboard.press("KeyM")
        expect_state(page, "!window.astromechaState.paused")
        canvas.click()
        page.wait_for_function("document.pointerLockElement === document.getElementById('canvas')", timeout=20000)
        expect_state(page, "window.astromechaState.armed && window.astromechaState.mouse_captured")
        check(result, "focus loss recovery with explicit pointer gesture", True)
        page.keyboard.press("KeyM")
        expect_state(page, "window.astromechaState.paused")
        zoom = state(page)["camera_distance"]
        page.wait_for_timeout(1000)
        page.screenshot(path=str(output / "ordinary.png"))
        # Reload the same immutable directory using the same browser context.
        result["warm_start_ms"] = ready(page, url)
        check(result, "warm reload retains exact build and real backend",
              page.evaluate("astromechaBuild.commit") == commit and state(page)["backend"] == "RapierPhysicsServer3D")
        shell_geometry(page, result, "warm reload retains toolbar and canvas layout")
        check(result, "settings persist on warm reload", abs(state(page)["camera_distance"] - zoom) < .01, {"saved": zoom, "loaded": state(page)["camera_distance"]})
        check(result, "browser uncaught exceptions", not result["page_errors"], result["page_errors"])
        check(result, "no procedural sample-playback rejection", not [r for r in result["console"] if "stream that cannot be sampled" in r["text"]], result["console"][-15:])
        check(result, "runtime HTTP responses", not [r for r in result["responses"] if r["status"] >= 400], result["responses"])
        result["status"] = "PASS"
    except Exception as error:
        result["error"] = repr(error)
        result["traceback"] = traceback.format_exc()
        try:
            result["last_state"] = state(page)
            page.screenshot(path=str(output / "ordinary-failure.png"), timeout=5000)
        except Exception:
            pass
    finally:
        write_json(output / "ordinary.json", result)
        print("ORDINARY BROWSER", result["status"], len(result["checks"]), result.get("error", ""), flush=True)
        context.close()
    return result["status"] == "PASS"

def shared_probe(browser, url, output, kind):
    context = browser.new_context(viewport={"width": 1280, "height": 720})
    page = context.new_page()
    result = {"kind": kind, "checks": [], "console": [], "page_errors": [], "request_failures": [], "responses": [], "status": "FAIL"}
    observe(page, result)
    try:
        page.goto(url + "?probe=" + kind, wait_until="domcontentloaded", timeout=90000)
        page.locator("#play").click(timeout=90000)
        name = "ASTROMECHA_EXPORTED_RESULT" if kind == "smoke" else "ASTROMECHA_ASTEROID_STRESS_RESULT"
        evidence = wait_marker(page, result, name, 300)
        result["evidence"] = evidence
        check(result, "shared ordinary exported probe exact backend and all predicates",
              evidence.get("is_exported") is True and evidence.get("backend_3d") == "RapierPhysicsServer3D"
              and evidence.get("failures") == 0 and evidence.get("checks", 0) >= (26 if kind == "smoke" else 9), evidence)
        if kind == "smoke":
            check(result, "all original smoke cases pass", all(row.get("pass") is True for row in evidence["cases"]))
            check(result, "Rapier version", evidence.get("rapier") == "0.36.1")
        else:
            check(result, "stress release identity", evidence.get("rapier_version") == "0.36.1"
                  and evidence.get("execution_entry") == "ordinary_application" and evidence.get("passed") is True)
        check(result, "browser uncaught exceptions", not result["page_errors"], result["page_errors"])
        result["status"] = "PASS"
    except Exception as error:
        result["error"] = repr(error)
        result["traceback"] = traceback.format_exc()
        try:
            page.screenshot(path=str(output / (kind + "-failure.png")), timeout=5000)
        except Exception:
            pass
    finally:
        write_json(output / (kind + ".json"), result)
        print("SHARED PROBE", kind, result["status"], result.get("error", ""), flush=True)
        context.close()
    return result["status"] == "PASS"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--browser", choices=["chromium", "firefox", "both"], default="both")
    args = parser.parse_args()
    args.site = args.site.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = verify_site(args.site)
    commit = manifest["source"]["commit"]
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(args.site)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = "http://127.0.0.1:" + str(server.server_port) + "/index.html"
    result = {"schema": 1, "source": manifest["source"], "status": "FAIL", "renderer": "hosted software rendering",
              "scope": "initial browser gates; native equivalence, dense field comparison and live Pages qualification remain separate",
              "browsers": {}}
    try:
        with sync_playwright() as playwright:
            for name in (["chromium", "firefox"] if args.browser == "both" else [args.browser]):
                output = args.output / name
                output.mkdir(exist_ok=True)
                info = {}
                result["browsers"][name] = info
                try:
                    if name == "chromium":
                        browser = playwright.chromium.launch(headless=False, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"])
                    else:
                        browser = playwright.firefox.launch(headless=False, firefox_user_prefs={"webgl.force-enabled": True})
                    info["version"] = browser.version
                    try:
                        info["ordinary"] = ordinary(browser, url, output, commit)
                        info["shared_smoke"] = shared_probe(browser, url, output, "smoke")
                        info["shared_stress"] = shared_probe(browser, url, output, "stress")
                    finally:
                        browser.close()
                except Exception as error:
                    info["error"] = repr(error)
        result["status"] = "PASS" if result["browsers"] and all(
            all(info.get(gate) is True for gate in ("ordinary", "shared_smoke", "shared_stress"))
            for info in result["browsers"].values()) else "FAIL"
        verify_site(args.site)
    finally:
        server.shutdown()
        write_json(args.output / "browser-report.json", result)
    return 0 if result["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
