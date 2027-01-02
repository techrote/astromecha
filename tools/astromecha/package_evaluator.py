"""Build and qualify the extracted ASTROMECHA native product on its target OS."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import traceback
import zipfile

from runtime import (ROOT, ENGINE_VERSION, MAIN_SCENE, stage_project, sha256,
                     verify_source, write_json, run_logged, dependencies, audit_licenses)

# A historical helper also has the module name "qualify". Resolve this runner by
# its own file even if another caller has already imported the donor namesake.
_qualifier_spec = importlib.util.spec_from_file_location(
    "astromecha_native_qualification", Path(__file__).with_name("qualify.py"))
if _qualifier_spec is None or _qualifier_spec.loader is None:
    raise ImportError("ASTROMECHA qualification runner is unavailable")
qualify = importlib.util.module_from_spec(_qualifier_spec)
_qualifier_spec.loader.exec_module(qualify)


def write_zip(product: Path, archive: Path) -> None:
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as result:
        for path in sorted(product.rglob("*")):
            if path.is_file():
                result.write(path, "ASTROMECHA/" + path.relative_to(product).as_posix())


def snapshot(product: Path) -> dict:
    return {path.relative_to(product).as_posix(): {"sha256": sha256(path), "bytes": path.stat().st_size}
            for path in sorted(product.rglob("*")) if path.is_file() and path.name != "MANIFEST.json"}


def verify_payload(directory: Path, manifest: dict) -> None:
    for relative, expected in manifest.items():
        if sha256(directory / relative) != expected["sha256"]:
            raise RuntimeError("Extracted payload changed: " + relative)


TRAVERSAL_SMOKES = (
    ("traversal-tether", "--astromecha-harpoon-smoke", "HARPOON_GAME_SUMMARY ", 11),
    ("traversal-panel", "--astromecha-harpoon-panel-smoke", "HARPOON_PANEL_RESULT ", 18),
    ("traversal-wrap", "--astromecha-harpoon-wrap-smoke", "HARPOON_WRAP_RESULT ", 9),
    ("fragment-timing", "--astromecha-fragment-timing-smoke", "FRAGMENT_TIMING_RESULT ", 17),
)


def run_isolated_extracted(command: list[str], output: Path, **kwargs) -> dict:
    """Keep ordinary user preferences independent in every extracted probe.

    Source qualification intentionally exercises preference writes (including
    toggle-to-hold). An extracted flight probe must start from its own clean
    user-data namespace rather than inherit those test-side settings.
    """
    profile = output.parent / "extracted-user-profiles" / output.stem
    profile.mkdir(parents=True, exist_ok=False)
    locations = {
        "APPDATA": profile / "roaming",
        "LOCALAPPDATA": profile / "local",
        "XDG_DATA_HOME": profile / "data",
        "XDG_CONFIG_HOME": profile / "config",
        "XDG_CACHE_HOME": profile / "cache",
    }
    for path in locations.values():
        path.mkdir()
    previous = {key: os.environ.get(key) for key in locations}
    try:
        os.environ.update({key: str(path) for key, path in locations.items()})
        # run_logged is synchronous and inherits the process environment.
        row = run_logged(command, output, **kwargs)
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return {**row, "isolated_user_profile": str(profile.relative_to(output.parent))}


def validate_traversal_smoke(result: dict, minimum: int) -> bool:
    """Reject missing, incomplete or contradictory ordinary-app receipts."""
    return bool(isinstance(result, dict)
                and all(type(result.get(key)) is int for key in ("completed", "passed", "failed"))
                and result["completed"] >= minimum and result["failed"] == 0
                and result["passed"] == result["completed"]
                and result.get("failures", []) == [])


def validate_smoke(result: dict) -> bool:
    return bool(result and result.get("failures") == 0 and result.get("checks", 0) >= 26
                and isinstance(result.get("cases"), list) and len(result["cases"]) == result["checks"]
                and all(isinstance(row, dict) and row.get("pass") is True for row in result["cases"])
                and result.get("is_exported") is True and result.get("main_scene") == MAIN_SCENE
                and result.get("backend_3d") == "RapierPhysicsServer3D"
                and result.get("rapier") == "0.36.1"
                and result.get("engine") == "4.7.2-stable (official)")


def validate_release_stress(result: dict) -> bool:
    return bool(result and isinstance(result.get("checks"), (int, float))
                and result["checks"] >= 9 and result.get("failures") == 0
                and result.get("passed") is True and result.get("failed_assertions") == []
                and result.get("backend_3d") == "RapierPhysicsServer3D"
                and result.get("rapier_version") == "0.36.1"
                and result.get("is_exported") is True and result.get("editor_feature") is False
                and result.get("debug_feature") is False
                and result.get("execution_entry") == "ordinary_application"
                and isinstance(result.get("engine"), dict)
                and result["engine"].get("string") == "4.7.2-stable (official)")


def validate_arms_smoke(result: dict) -> bool:
    return bool(result and result.get("failures") == 0 and result.get("checks", 0) >= 23
                and result.get("is_exported") is True
                and result.get("backend_3d") == "RapierPhysicsServer3D"
                and result.get("rapier_version") == "0.36.1"
                and result.get("engine") == "4.7.2-stable (official)"
                and len(result.get("cases", [])) == result["checks"]
                and all(row.get("pass") is True for row in result["cases"]))


def validate_arms_recoil(result: dict) -> bool:
    return bool(result and result.get("failures") == 0 and result.get("checks", 0) >= 66
                and result.get("shots", 0) >= 8 and result.get("is_exported") is True
                and result.get("main_scene") == MAIN_SCENE
                and result.get("backend_3d") == "RapierPhysicsServer3D"
                and result.get("rapier_version") == "0.36.1"
                and result.get("engine") == "4.7.2-stable (official)")


def validate_cumulative_smoke(result: dict) -> bool:
    checks = result.get("checks", []) if isinstance(result, dict) else []
    return bool(result and result.get("failures") == 0
                and isinstance(checks, list) and len(checks) >= 35
                and all(isinstance(row, dict) and row.get("pass") is True for row in checks)
                and result.get("backend") == "RapierPhysicsServer3D"
                and result.get("rapier_version") == "0.36.1"
                and result.get("engine") == "4.7.2-stable (official)"
                and result.get("is_exported") is True
                and result.get("editor_feature") is False
                and result.get("debug_feature") is False
                and result.get("execution_entry") == "ordinary_application"
                and result.get("template_feature") is True
                and result.get("release_feature") is True
                and result.get("main_scene") == MAIN_SCENE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "astromecha-toolchain")
    parser.add_argument("--allow-dirty", action="store_true", help="Preflight only: dirty provenance is retained")
    args = parser.parse_args()
    target = {"Windows": "windows", "Linux": "linux"}.get(platform.system())
    if target is None:
        raise RuntimeError("Native evaluator qualification supports Windows and Linux x86-64")
    args.output = args.output.resolve()
    if args.output.exists() and any(args.output.iterdir()):
        raise ValueError("Use a fresh output directory")
    args.output.mkdir(parents=True, exist_ok=True)
    stage = args.stage or Path(tempfile.mkdtemp(prefix="astromecha-product-stage-"))
    product_root = Path(tempfile.mkdtemp(prefix="astromecha-product-"))
    product = product_root / "ASTROMECHA"
    product.mkdir()
    report = {"schema": 1, "status": "RUNNING", "target": target, "checks": [],
              "disposition": "DRAFT_HOLD", "owner_control_feel": "NOT_RUN", "owner_hardware_performance": "NOT_RUN"}
    try:
        staged = stage_project(stage, args.cache, args.allow_dirty, notices=True)
        report["source"] = staged["source"]
        report["notice_audit"] = staged["notice_audit"]
        manifest = json.loads((stage / "astromecha-source-files.json").read_text(encoding="utf-8"))
        engine = staged["engine"]
        base = [engine, "--headless", "--path", str(stage)]
        for title, flags in [
            ("import", ["--editor", "--import", "--quit"]),
            ("engine-notices", ["--script", "res://tools/astromecha/write_notices.gd"]),
        ]:
            row = run_logged(base + flags, args.output / (title + ".log"), timeout=240, abort_on_script_error=True)
            report["checks"].append({"step": title, **row})
            if row["returncode"] or row["script_errors"]:
                raise RuntimeError(title + " failed; see its complete log")
        report["qualification"] = qualify.run(stage, args.output / "source-qualification")
        if report["qualification"]["status"] != "PASS":
            raise RuntimeError("Native source qualification failed")
        report["source_integrity_after_tests"] = verify_source(stage, manifest)
        templates = args.cache / ("templates-" + ENGINE_VERSION)
        report["templates"] = dependencies.install_templates(ENGINE_VERSION, args.cache, templates, (target,))
        name = "ASTROMECHA Windows" if target == "windows" else "ASTROMECHA Linux"
        export_platform = "Windows Desktop" if target == "windows" else "Linux"
        executable = product / ("ASTROMECHA.exe" if target == "windows" else "ASTROMECHA.x86_64")
        release = templates / ("windows_release_x86_64.exe" if target == "windows" else "linux_release.x86_64")
        debug = templates / ("windows_debug_x86_64.exe" if target == "windows" else "linux_debug.x86_64")
        preset = ('[preset.0]\nname=' + json.dumps(name) + '\nplatform=' + json.dumps(export_platform)
                  + '\nrunnable=true\nadvanced_options=true\nexport_filter="all_resources"\n'
                  + 'include_filter="astromecha-build.json"\n'
                  + 'exclude_filter="artifacts/*,tools/*,docs/*,addons/rapier/licenses/*,art_source/*"\n'
                  + 'export_path=""\nscript_export_mode=2\n\n[preset.0.options]\n'
                  + 'custom_template/debug=' + json.dumps(debug.as_posix())
                  + '\ncustom_template/release=' + json.dumps(release.as_posix())
                  + '\nbinary_format/architecture="x86_64"\nbinary_format/embed_pck=false\n'
                  + 'texture_format/s3tc_bptc=true\ntexture_format/etc2_astc=false\n'
                  + 'debug/export_console_wrapper=2\ncodesign/enable=false\napplication/modify_resources=false\n')
        (stage / "export_presets.cfg").write_text(preset, encoding="utf-8")
        row = run_logged(base + ["--editor", "--export-release", name, str(executable)],
                         args.output / "export.log", timeout=360, abort_on_script_error=True)
        report["checks"].append({"step": "export", **row})
        if row["returncode"] or row["script_errors"] or not executable.is_file():
            raise RuntimeError("Native product export failed")
        if target == "linux":
            executable.chmod(0o755)
        native_suffix = "x86_64-pc-windows-msvc.dll" if target == "windows" else "x86_64-unknown-linux-gnu.so"
        native_rows = [row for row in staged["runtime_files"]
                       if "/bin/editor/" not in row["path"] and row["path"].endswith(native_suffix)]
        if len(native_rows) != 1:
            raise RuntimeError("Expected exactly one selected 3D runtime binary")
        native = product / Path(native_rows[0]["path"]).name
        if sha256(native) != native_rows[0]["sha256"]:
            raise RuntimeError("Exported Rapier bytes differ from pinned release")
        notices = product / "notices"
        notices.mkdir()
        shutil.copytree(stage / "addons/rapier/licenses", notices / "Rapier-native-dependencies")
        report["packaged_notice_verification"] = audit_licenses.verify(notices / "Rapier-native-dependencies")
        shutil.copy2(stage / "Godot-embedded-notices.txt", notices / "Godot-embedded-notices.txt")
        for filename in ["LICENSE_STATUS.md", "THIRD_PARTY_NOTICES.md"]:
            shutil.copy2(stage / filename, notices / filename)
        for filename in ["LICENSE-GODOT.txt", "LICENSE-RAPIER.txt"]:
            path = stage / "addons/rapier" / filename
            if path.is_file():
                shutil.copy2(path, notices / filename)
        for source_name, product_name in [("cumulative-flight-articulation-001/OWNER-GUIDE.md", "START-HERE.md"), ("owner-guide.md", "LEGACY-START-HERE.md"),
                                           ("assets-blender-integration.md", "BLENDER-INTEGRATION.md"),
                                           ("controls-and-first-flight.md", "CONTROLS.md"), ("qualification.md", "QUALIFICATION-NOTES.md"),
                                           ("articulated-contact-001/OWNER-GUIDE.md", "ARM-LAB-CONTROLS.md")]:
            source = stage / "docs/astromecha" / source_name
            if source.exists():
                if product_name == "START-HERE.md":
                    # The portable guide's local link follows the packaged name.
                    guide = source.read_text(encoding="utf-8").replace(
                        "(controls-and-first-flight.md)", "(CONTROLS.md)")
                    guide = ("Experimental / Draft / HOLD. This source-matched portable application "
                             "starts with ESDF / Acro and a physical industrial port arm. "
                             "Extract the complete folder and run 000PLAY.bat on Windows or 000PLAY.sh on Linux.\n\n"
                             + guide + "\n\nHistorical comparison: [original owner guide](LEGACY-START-HERE.md), "
                             "[legacy controls](CONTROLS.md), and [arm laboratory reference](ARM-LAB-CONTROLS.md).\n")
                    (product / product_name).write_text(guide, encoding="utf-8")
                else:
                    shutil.copy2(source, product / product_name)
        if target == "windows":
            (product / "000PLAY.bat").write_bytes(b'@echo off\r\nsetlocal\r\ncd /d "%~dp0"\r\nstart "ASTROMECHA" /wait "%~dp0ASTROMECHA.exe" %*\r\nexit /b %errorlevel%\r\n')
        else:
            launcher = product / "000PLAY.sh"
            launcher.write_text('#!/usr/bin/env sh\nset -eu\ncd "$(dirname "$0")"\nexec ./ASTROMECHA.x86_64 "$@"\n', encoding="utf-8")
            launcher.chmod(0o755)
        provenance = {"source": staged["source"], "engine": ENGINE_VERSION, "rapier": "0.36.1",
                      "engine_sha256": staged["engine_sha256"], "runtime_dimensions": ["3d"],
                      "authenticated_archives": staged["dependency_install"]["archives"],
                      "runtime_native": native_rows[0], "templates": report["templates"],
                      "main_scene": MAIN_SCENE, "disposition": "DRAFT_HOLD", "owner_acceptance": "NOT_RUN"}
        write_json(product / "PROVENANCE.json", provenance)
        write_json(product / "SOURCE-FILES.json", manifest)
        write_json(product / "SOURCE-QUALIFICATION.json", report["qualification"])
        payload = snapshot(product)
        write_json(product / "MANIFEST.json", {"source": staged["source"], "files": payload, "self_excluded": True})
        interim = args.output / ("unqualified-" + target + ".zip")
        write_zip(product, interim)
        extracted_root = Path(tempfile.mkdtemp(prefix="ASTROMECHA extracted portable "))
        with zipfile.ZipFile(interim) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("ZIP CRC failure")
            archive.extractall(extracted_root)
        extracted = extracted_root / "ASTROMECHA"
        verify_payload(extracted, payload)
        test_executable = extracted / executable.name
        if target == "linux":
            test_executable.chmod(0o755)
        # Run the actual unmodified main scene from the extracted product,
        # including physical tool/destruction and native backend assertions.
        row = run_isolated_extracted([str(test_executable), "--headless", "--fixed-fps", "60", "--", "--legacy-controls", "--astromecha-smoke"],
                         args.output / "extracted-main.log", timeout=180, cwd=extracted, abort_on_script_error=True)
        report["checks"].append({"step": "extracted-product", **row})
        log = (args.output / "extracted-main.log").read_text(encoding="utf-8", errors="replace")
        found = [line.split("ASTROMECHA_EXPORTED_RESULT ", 1)[1] for line in log.splitlines()
                 if "ASTROMECHA_EXPORTED_RESULT " in line]
        result = json.loads(found[0]) if len(found) == 1 else None
        report["extracted_result"] = result
        if row["returncode"] or row["script_errors"] or not validate_smoke(result):
            raise RuntimeError("Actual extracted application failed qualification")
        arm_log = args.output / "extracted-arm-application.log"
        arm_row = run_isolated_extracted(
            [str(test_executable), "--headless", "--fixed-fps", "60", "--", "--legacy-controls", "--astromecha-arms-smoke",
             "--report=" + str(args.output / "extracted-arm-application-trace.json")],
            arm_log, timeout=300, cwd=extracted, abort_on_script_error=True)
        report["checks"].append({"step": "extracted-arm-application", **arm_row})
        arm_text = arm_log.read_text(encoding="utf-8", errors="replace")
        arm_found = [line.split("ASTROMECHA_ARM_APPLICATION_RESULT ", 1)[1]
                     for line in arm_text.splitlines() if "ASTROMECHA_ARM_APPLICATION_RESULT " in line]
        arm_result = json.loads(arm_found[0]) if len(arm_found) == 1 else None
        report["extracted_arm_application"] = arm_result
        if arm_row["returncode"] or arm_row["script_errors"] or not validate_arms_smoke(arm_result):
            raise RuntimeError("Extracted articulated-contact application qualification failed")
        recoil_log = args.output / "extracted-arm-recoil.log"
        recoil_row = run_isolated_extracted(
            [str(test_executable), "--headless", "--fixed-fps", "60", "--", "--legacy-controls", "--astromecha-arms-recoil-smoke",
             "--report=" + str(args.output / "extracted-arm-recoil-trace.json")],
            recoil_log, timeout=300, cwd=extracted, abort_on_script_error=True)
        report["checks"].append({"step": "extracted-arm-recoil-lifecycle", **recoil_row})
        recoil_text = recoil_log.read_text(encoding="utf-8", errors="replace")
        recoil_found = [line.split("ASTROMECHA_ARM_RECOIL_RESULT ", 1)[1]
                        for line in recoil_text.splitlines() if "ASTROMECHA_ARM_RECOIL_RESULT " in line]
        recoil_result = json.loads(recoil_found[0]) if len(recoil_found) == 1 else None
        report["extracted_arm_recoil_lifecycle"] = recoil_result
        if recoil_row["returncode"] or recoil_row["script_errors"] or not validate_arms_recoil(recoil_result):
            raise RuntimeError("Extracted arm recoil and material lifecycle qualification failed")
        # No preset override: verify the extracted product's actual fresh ESDF default.
        cumulative_log = args.output / "extracted-cumulative-application.log"
        cumulative_row = run_isolated_extracted(
            [str(test_executable), "--headless", "--fixed-fps", "60", "--", "--astromecha-cumulative-smoke",
             "--report=" + str(args.output / "extracted-cumulative-application-trace.json")],
            cumulative_log, timeout=300, cwd=extracted, abort_on_script_error=True)
        report["checks"].append({"step": "extracted-cumulative-application", **cumulative_row})
        cumulative_text = cumulative_log.read_text(encoding="utf-8", errors="replace")
        cumulative_found = [line.split("ASTROMECHA_ESDF_ARTICULATION_RESULT ", 1)[1]
                            for line in cumulative_text.splitlines() if "ASTROMECHA_ESDF_ARTICULATION_RESULT " in line]
        cumulative_result = json.loads(cumulative_found[0]) if len(cumulative_found) == 1 else None
        report["extracted_cumulative_application"] = cumulative_result
        if cumulative_row["returncode"] or cumulative_row["script_errors"] or not validate_cumulative_smoke(cumulative_result):
            raise RuntimeError("Extracted cumulative flight and articulation qualification failed")
        # Qualify the recovered traversal and timing increments through the same
        # extracted release executable, not the editor or an unpublished script.
        report["extracted_traversal"] = {}
        for name, flag, marker, minimum in TRAVERSAL_SMOKES:
            step = "extracted-" + name
            log = args.output / (step + ".log")
            run = run_isolated_extracted([str(test_executable), "--headless", "--fixed-fps", "60", "--",
                              "--esdf-controls", flag], log, timeout=320, cwd=extracted,
                             abort_on_script_error=True)
            report["checks"].append({"step": step, **run})
            found = [line.split(marker, 1)[1] for line in log.read_text(
                encoding="utf-8", errors="replace").splitlines() if marker in line]
            result = json.loads(found[0]) if len(found) == 1 else None
            report["extracted_traversal"][name] = result
            if run["returncode"] or run["script_errors"] or not validate_traversal_smoke(result, minimum):
                raise RuntimeError("Extracted " + name + " qualification failed")
        # Measure the full native debris budget with the actual release binary.
        # Source/editor timings are a different workload and are not substituted
        # for this run; neither one is owner-machine rendering acceptance.
        # The release template ignores --script and launches its ordinary scene.
        # Enter the shared stress probe through that scene's explicit user flag.
        stress_log = args.output / "extracted-release-debris-stress.log"
        stress_row = run_isolated_extracted(
            [str(test_executable), "--headless", "--fixed-fps", "60", "--", "--astromecha-stress"],
            stress_log, timeout=300, cwd=extracted, abort_on_script_error=True)
        report["checks"].append({"step": "extracted-release-debris-stress", **stress_row})
        stress_text = stress_log.read_text(encoding="utf-8", errors="replace")
        stress_found = [line.split("ASTROMECHA_ASTEROID_STRESS_RESULT ", 1)[1]
                        for line in stress_text.splitlines() if "ASTROMECHA_ASTEROID_STRESS_RESULT " in line]
        stress_result = json.loads(stress_found[0]) if len(stress_found) == 1 else None
        report["extracted_release_stress"] = stress_result
        report["extracted_release_stress_scope"] = "Native release debris-budget load; not owner GPU/frame-pacing acceptance"
        if stress_row["returncode"] or stress_row["script_errors"] or not validate_release_stress(stress_result):
            raise RuntimeError("Extracted release debris-budget qualification failed")
        # Preserve the chain from the already tested extracted ZIP to the final
        # deliverable. Re-snapshotting alone could otherwise bless changed native
        # bytes between the extraction test and the final report/repack.
        verify_payload(product, payload)
        qualified_files = set(payload) | {"MANIFEST.json"}
        actual_files = {path.relative_to(product).as_posix() for path in product.rglob("*") if path.is_file()}
        if actual_files != qualified_files:
            raise RuntimeError("Product file set changed after extracted qualification")
        report.update(status="PASS", extracted_from_zip=True, extracted_path_contains_spaces=True,
                      payload_files_verified=len(payload), qualified_payload_rechecked_before_repack=True,
                      source_integrity_final=verify_source(stage, manifest))
        write_json(product / "EXPORT-QUALIFICATION.json", report)
        # Keep the tested hashes for every existing file. Only this new report
        # is admitted to the final manifest; never replace tested binary hashes
        # with a fresh snapshot of potentially changed bytes.
        payload = {**payload, "EXPORT-QUALIFICATION.json": {
            "sha256": sha256(product / "EXPORT-QUALIFICATION.json"),
            "bytes": (product / "EXPORT-QUALIFICATION.json").stat().st_size}}
        write_json(product / "MANIFEST.json", {"source": staged["source"], "files": payload, "self_excluded": True})
        label = "Windows" if target == "windows" else "Linux"
        final = args.output / ("ASTROMECHA-CUMULATIVE-001-" + staged["source"]["commit"][:12] + "-" + label + ".zip")
        write_zip(product, final)
        with zipfile.ZipFile(final) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("Final ZIP CRC failure")
            expected_members = {"ASTROMECHA/" + relative for relative in payload} | {"ASTROMECHA/MANIFEST.json"}
            if sorted(archive.namelist()) != sorted(expected_members):
                raise RuntimeError("Final ZIP file set differs from qualified payload")
            for relative, expected in payload.items():
                if hashlib.sha256(archive.read("ASTROMECHA/" + relative)).hexdigest() != expected["sha256"]:
                    raise RuntimeError("Final ZIP differs from qualified payload: " + relative)
        report["archive"] = {"file": final.name, "sha256": sha256(final), "bytes": final.stat().st_size}
        (args.output / (final.name + ".sha256")).write_text(report["archive"]["sha256"] + "  " + final.name + "\n", encoding="utf-8")
        interim.unlink()
        shutil.rmtree(extracted_root)
    except Exception as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error), traceback=traceback.format_exc())
    write_json(args.output / "delivery-report.json", report)
    print(json.dumps({key: report.get(key) for key in ("status", "source", "archive", "error")}, indent=2), flush=True)
    # Temporary product is retained on failure for inspection; successful bytes
    # and source provenance are in the final archive and delivery report.
    if report["status"] == "PASS":
        shutil.rmtree(product_root)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
