"""Prepare byte-authenticated Web export for a separately identified static preview.

The hosting transport compresses oversized WASM with HTTP Content-Encoding.
Decoded assets remain byte-identical to the qualified export; the original
MANIFEST and PROVENANCE remain unchanged. This is not a qualification gate.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def prepare(site: Path, output: Path, source: str) -> dict:
    manifest = json.loads((site / "MANIFEST.json").read_text())
    build = json.loads((site / "build.json").read_text())
    if manifest["source"]["commit"] != source or build["commit"] != source or build["dirty"]:
        raise ValueError("Preview requires the requested clean exact-source export")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Use an empty preview asset directory")
    for name, row in manifest["files"].items():
        path = site / name
        if path.is_symlink() or not path.resolve().is_relative_to(site.resolve()):
            raise ValueError("Invalid manifest path: " + name)
        data = path.read_bytes()
        if len(data) != row["bytes"] or digest(data) != row["sha256"]:
            raise ValueError("Export identity mismatch: " + name)
    shutil.copytree(site, output, dirs_exist_ok=True)
    receipt = {"schema": 1, "source": manifest["source"], "disposition": "EXPERIMENTAL_DRAFT_HOLD",
               "original_manifest_sha256": digest((site / "MANIFEST.json").read_bytes()),
               "qualification": "REFER_TO_SOURCE_MATCHED_CAMPAIGNS", "transport": []}
    headers = ["/*", "  Cache-Control: no-cache", "  X-Robots-Tag: noindex", ""]
    for path in sorted(output.rglob("*")):
        if not path.is_file() or path.stat().st_size <= 25 * 1024 * 1024:
            continue
        if path.suffix != ".wasm":
            raise ValueError("Unsupported oversized static asset: " + str(path))
        data = path.read_bytes()
        encoded = gzip.compress(data, compresslevel=9, mtime=0)
        if len(encoded) > 25 * 1024 * 1024 or gzip.decompress(encoded) != data:
            raise ValueError("Invalid lossless WASM transport")
        path.write_bytes(encoded)
        relative = path.relative_to(output).as_posix()
        receipt["transport"].append({"path": relative, "content_encoding": "gzip",
            "decoded_bytes": len(data), "decoded_sha256": digest(data),
            "encoded_bytes": len(encoded), "encoded_sha256": digest(encoded)})
        headers += ["/" + relative, "  Content-Encoding: gzip", "  Content-Type: application/wasm", ""]
    (output / "_headers").write_text("\n".join(headers))
    (output / "HOSTING-TRANSPORT.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.site.resolve(), args.output.resolve(), args.source), indent=2))


if __name__ == "__main__":
    main()
