"""Authenticated, isolated ASTROMECHA Web evaluator export. No publication on export alone."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import traceback
import zipfile

from runtime import ENGINE_VERSION, ROOT, dependencies, stage_project, sha256, verify_source, write_json, run_logged
from package_evaluator import snapshot, verify_payload

def extract_member(archive, member, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(member) as source, destination.open("wb") as out:
        shutil.copyfileobj(source, out)
    return {"member": member.filename, "sha256": sha256(destination), "bytes": destination.stat().st_size}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "astromecha-toolchain")
    args = parser.parse_args()
    output = args.output.resolve()
    cache = args.cache.resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError("Use a fresh output directory")
    output.mkdir(parents=True, exist_ok=True)
    product = output / "site"
    product.mkdir()
    stage = Path(tempfile.mkdtemp(prefix="astromecha-web-stage-"))
    report = {"schema": 1, "status": "FAIL", "disposition": "DRAFT_HOLD",
              "browser_qualification": "NOT_RUN", "threads": False, "extensions": True}
    try:
        staged = stage_project(stage, cache, notices=True)
        report["source"] = staged["source"]
        report["native_staging"] = staged["dependency_install"]
        report["engine_sha256"] = staged["engine_sha256"]
        manifest = json.loads((stage / "astromecha-source-files.json").read_text(encoding="utf-8"))
        lock = dependencies.load_lock()
        archive, receipt = dependencies.acquire(lock["rapier"]["assets"]["3d"], cache / "archives")
        report["rapier_archive"] = receipt
        with zipfile.ZipFile(archive) as z:
            members = [i for i in z.infolist() if i.filename.endswith(".wasm")]
            report["rapier_wasm_inventory"] = [{"member": i.filename, "bytes": i.file_size} for i in members]
            write_json(output / "export-report.json", report)
            required = "godot-rapier3d/bin/wasm-nothreads/godot_rapier.wasm"
            selected = [i for i in members if i.filename.endswith("/" + required) or i.filename == required]
            if len(selected) != 1:
                raise RuntimeError("Expected exactly one non-threaded release Rapier3D WASM in authenticated archive")
            dependencies.safe_member(selected[0], stage)
            report["rapier_wasm"] = extract_member(z, selected[0], stage / "addons" / required)
        templates, receipt = dependencies.acquire(lock["engines"][ENGINE_VERSION]["assets"]["templates"], cache / "archives")
        report["template_archive"] = receipt
        names = ("web_dlink_nothreads_debug.zip", "web_dlink_nothreads_release.zip")
        template_dir = stage / ".web-templates"
        with zipfile.ZipFile(templates) as z:
            report["web_template_inventory"] = [i.filename for i in z.infolist()
                                                if PurePosixPath(i.filename).name.startswith("web")]
            write_json(output / "export-report.json", report)
            for name in names:
                entries = [i for i in z.infolist() if PurePosixPath(i.filename).name == name]
                if len(entries) != 1:
                    raise RuntimeError("Official template archive missing " + name)
                dependencies.safe_member(entries[0], template_dir)
                report.setdefault("templates", []).append(extract_member(z, entries[0], template_dir / name))
        # No native project changes in this staging step; the source has explicit Web overrides.
        engine = staged["engine"]
        base = [engine, "--headless", "--path", str(stage)]
        for name, flags in [("import", ["--editor", "--import", "--quit"]),
                            ("notices", ["--script", "res://tools/astromecha/write_notices.gd"])]:
            row = run_logged(base + flags, output / (name + ".log"), timeout=240, abort_on_script_error=True)
            report[name] = row
            if row["returncode"] or row["script_errors"]:
                raise RuntimeError(name + " failed")
        shell = stage / "tools/astromecha/web/shell.html"
        preset = (
            '[preset.0]\nname="ASTROMECHA Web"\nplatform="Web"\nrunnable=true\n'
            'advanced_options=true\nexport_filter="all_resources"\ninclude_filter="astromecha-build.json"\n'
            'exclude_filter="artifacts/*,tools/*,docs/*,addons/rapier/licenses/*,art_source/*"\n'
            'export_path=""\nscript_export_mode=2\n\n[preset.0.options]\n'
            'custom_template/debug=' + json.dumps((template_dir / names[0]).as_posix()) + '\n'
            'custom_template/release=' + json.dumps((template_dir / names[1]).as_posix()) + '\n'
            'variant/extensions_support=true\nvariant/thread_support=false\n'
            'html/custom_html_shell=' + json.dumps(shell.as_posix()) + '\n'
            'html/canvas_resize_policy=0\nhtml/focus_canvas_on_start=true\nhtml/export_icon=false\n'
            'vram_texture_compression/for_desktop=true\nvram_texture_compression/for_mobile=false\n'
            'progressive_web_app/enabled=false\n'
        )
        (stage / "export_presets.cfg").write_text(preset, encoding="utf-8")
        (output / "export_presets.cfg").write_text(preset, encoding="utf-8")
        row = run_logged(base + ["--editor", "--export-release", "ASTROMECHA Web", str(product / "index.html")],
                         output / "export.log", timeout=360, abort_on_script_error=True)
        report["export"] = row
        if row["returncode"] or row["script_errors"]:
            raise RuntimeError("Web export failed")
        for name in ("index.html", "index.js", "index.pck", "index.wasm"):
            if not (product / name).is_file() or not (product / name).stat().st_size:
                raise RuntimeError("Missing runtime file " + name)
        linked = [p for p in product.rglob("*.wasm") if sha256(p) == report["rapier_wasm"]["sha256"]]
        if len(linked) != 1:
            raise RuntimeError("Export does not contain exactly one byte-identical Rapier WASM")
        report["exported_rapier"] = linked[0].relative_to(product).as_posix()
        shutil.copy2(stage / "astromecha-build.json", product / "build.json")
        shutil.copy2(stage / "astromecha-source-files.json", product / "SOURCE-FILES.json")
        notices = product / "notices"
        notices.mkdir()
        shutil.copytree(stage / "addons/rapier/licenses", notices / "Rapier-native-dependencies")
        shutil.copy2(stage / "Godot-embedded-notices.txt", notices)
        for name in ("LICENSE_STATUS.md", "THIRD_PARTY_NOTICES.md"):
            shutil.copy2(stage / name, notices)
        for name in ("LICENSE-GODOT.txt", "LICENSE-RAPIER.txt"):
            path = stage / "addons/rapier" / name
            if path.is_file():
                shutil.copy2(path, notices)
        report["source_integrity"] = verify_source(stage, manifest)
        report["status"] = "EXPORTED_NOT_QUALIFIED"
        report["payload_bytes"] = sum(p.stat().st_size for p in product.rglob("*") if p.is_file())
        write_json(product / "PROVENANCE.json", report)
        payload = snapshot(product)
        verify_payload(product, payload)
        write_json(product / "MANIFEST.json", {"source": staged["source"], "files": payload, "self_excluded": True})
    except Exception as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
    finally:
        write_json(output / "export-report.json", report)
        print(json.dumps({"status": report["status"], "error": report.get("error")}, indent=2), flush=True)
        shutil.rmtree(stage, ignore_errors=True)
    return 0 if report["status"] == "EXPORTED_NOT_QUALIFIED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
