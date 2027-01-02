"""ASTROMECHA-native, authenticated 3D staging. Historical staging stays intact."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
# Reuse the authenticated donor helpers without letting their directory shadow
# ASTROMECHA's own qualify.py (or another later import) in the caller.
_import_search_path = sys.path.copy()
try:
    sys.path.insert(0, str(ROOT / "tools/physical"))
    import install_dependencies as dependencies
    import audit_licenses
    from run_lab import run_logged
finally:
    sys.path[:] = _import_search_path

ENGINE_VERSION = "4.7.2-stable"
MAIN_SCENE = "res://scenes/astromecha/asteroid_run.tscn"


def sha256(path: Path) -> str:
    return dependencies.sha256(path)


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def source_identity() -> dict:
    def git(*args):
        # Leading spaces carry index/worktree meaning in porcelain output.
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).rstrip("\n")
    status = git("status", "--porcelain=v1", "--untracked-files=all")
    return {"repository": "https://github.com/techrote/astromecha", "commit": git("rev-parse", "HEAD"),
            "tree": git("rev-parse", "HEAD^{tree}"), "dirty": bool(status), "status_porcelain": status,
            "historical_foundation": "bffbec9367ed7c1b5cc8e444d320a2b7406580be"}


def _source_paths() -> set[str]:
    paths = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "--cached", "--others",
                                     "--exclude-standard", "-z"]).split(b"\0")
    return {raw.decode("utf-8") for raw in paths if raw}


def _verify_checkout_snapshot(identity: dict, manifest: dict) -> None:
    def require_same_identity():
        current = source_identity()
        for key in ("commit", "tree", "dirty", "status_porcelain"):
            if current[key] != identity[key]:
                raise RuntimeError("Checkout changed while staging source: " + key)

    require_same_identity()
    current_files = {relative for relative in _source_paths() if (ROOT / relative).is_file()}
    if current_files != set(manifest):
        raise RuntimeError("Checkout source file set changed while staging")
    for relative, expected in manifest.items():
        source = ROOT / relative
        if source.is_symlink() or not source.is_file() or sha256(source) != expected["sha256"]:
            raise RuntimeError("Checkout source bytes changed while staging: " + relative)
    # Catch index, branch or file-set edits that happened during the byte pass.
    require_same_identity()


def copy_source(destination: Path, allow_dirty: bool) -> tuple[dict, dict]:
    identity = source_identity()
    if identity["dirty"] and not allow_dirty:
        raise RuntimeError("Commit the complete candidate before building a source-matched evaluator")
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Use an empty stage: " + str(destination))
    if destination == ROOT or ROOT in destination.parents or destination in ROOT.parents:
        raise ValueError("Stage must be separate from the checkout")
    destination.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for relative in sorted(_source_paths()):
        source = ROOT / relative
        if not source.is_file():
            if identity["dirty"]:
                continue
            raise RuntimeError("Tracked source missing: " + relative)
        if source.is_symlink():
            raise RuntimeError("Unexpected source symlink: " + relative)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        manifest[relative] = {"sha256": sha256(target), "bytes": target.stat().st_size}
    _verify_checkout_snapshot(identity, manifest)
    verify_source(destination, manifest)
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    identity.update(content_sha256=hashlib.sha256(encoded).hexdigest(), file_count=len(manifest),
                    checkout_rechecked_after_copy=True)
    return identity, manifest


def verify_source(stage: Path, manifest: dict) -> dict:
    for relative, expected in manifest.items():
        if not (stage / relative).is_file() or sha256(stage / relative) != expected["sha256"]:
            raise RuntimeError("Staged source changed: " + relative)
    return {"verified_files": len(manifest), "source_bytes_unchanged": True}


def stage_project(destination: Path, cache: Path, allow_dirty: bool = False, notices: bool = False) -> dict:
    destination = destination.resolve()
    identity, manifest = copy_source(destination, allow_dirty)
    # Reuse the independently pinned donor installer and its byte authentication.
    # The notice audit covers the upstream wrapper's entire Cargo.lock. Both
    # packages are acquired for that audit, then 2D is explicitly omitted from
    # the ASTROMECHA runtime. No native binary is patched or rebuilt.
    installed = dependencies.install(destination, ENGINE_VERSION, cache)
    receipt = json.loads(Path(installed["receipt"]).read_text(encoding="utf-8"))
    audit = audit_licenses.build(destination, cache / "native-notice-cache") if notices else None
    shutil.rmtree(destination / "addons/godot-rapier2d")
    (destination / "override.cfg").unlink()
    (destination / ".godot/extension_list.cfg").write_text("res://addons/godot-rapier3d/godot-rapier3d.gdextension\n", encoding="utf-8")
    selected = [row for row in receipt["installed_files"] if row["path"].startswith("addons/godot-rapier3d/")]
    for row in selected:
        if sha256(destination / row["path"]) != row["sha256"]:
            raise RuntimeError("Runtime native custody mismatch: " + row["path"])
    build = {**identity, "engine": ENGINE_VERSION, "rapier": "0.36.1", "main_scene": MAIN_SCENE,
             "disposition": "DRAFT_HOLD", "owner_acceptance": "NOT_RUN"}
    write_json(destination / "astromecha-build.json", build)
    write_json(destination / "astromecha-source-files.json", manifest)
    staged = {"schema": 1, "source": identity, "engine": str(installed["engine"]),
              "engine_sha256": sha256(Path(installed["engine"])), "main_scene": MAIN_SCENE,
              "dependency_install": receipt, "runtime_files": selected,
              "runtime_dimensions": ["3d"], "omitted_runtime_dimensions": ["2d"],
              "notice_audit": audit, "created_unix": time.time(), "disposition": "DRAFT_HOLD"}
    staged["source_integrity"] = verify_source(destination, manifest)
    write_json(destination / "astromecha-stage.json", staged)
    return staged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "astromecha-toolchain")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--allow-dirty", action="store_true", help="Development only; records dirty source explicitly")
    args, extra = parser.parse_known_args()
    if extra and extra[0] == "--":
        extra = extra[1:]
    stage = args.stage or Path(tempfile.mkdtemp(prefix="astromecha-stage-"))
    receipt = stage_project(stage, args.cache, args.allow_dirty)
    print(json.dumps({"stage": str(stage), "source": receipt["source"], "engine": receipt["engine"]}), flush=True)
    if args.prepare_only:
        return 0
    flags = ["--headless"] if args.headless else []
    return subprocess.call([receipt["engine"], "--path", str(stage), *flags, *extra])


if __name__ == "__main__":
    raise SystemExit(main())
