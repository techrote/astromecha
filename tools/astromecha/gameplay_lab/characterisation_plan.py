"""Resolve the explicit, bounded Mission 002 source and scenario matrix."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "tests/astromecha/gameplay_scenarios"


def resolve(config, current_sha):
    definitions = json.loads((BASE / "characterisation-002.json").read_text())
    specimens = {"candidate": {"source": current_sha, "export": True,
                               "binding_profile": "candidate"}, **config.get("specimens", {})}
    for key, specimen in specimens.items():
        if not re.fullmatch(r"[a-z0-9-]{1,32}", key):
            raise ValueError("invalid specimen id")
        if not re.fullmatch(r"[0-9a-f]{40}", specimen["source"]):
            raise ValueError("specimens require complete immutable source SHAs")
        if not specimen.get("export"):
            if not re.fullmatch(r"[0-9]+", str(specimen["export_run"])):
                raise ValueError("numeric historical export run required")
            if not specimen.get("artifact"):
                raise ValueError("historical artifact name required")
    jobs, ids = [], set()
    for row in config["jobs"]:
        j = {"specimen": "candidate", "browser": "firefox", "record": True,
             "instrumentation": True, "sync_marker": True, "max_wall": 1000,
             "width": 1280, "height": 720, "expected_seed": 1701, **row}
        if not re.fullmatch(r"[a-z0-9-]{1,48}", j["id"]) or j["id"] in ids:
            raise ValueError("invalid or duplicate job id")
        ids.add(j["id"])
        if j["specimen"] not in specimens or j["scenario"] not in definitions:
            raise ValueError("unresolved specimen or scenario")
        if j["browser"] not in ("chromium", "firefox"):
            raise ValueError("invalid browser")
        for key in ("record", "instrumentation", "sync_marker"):
            if type(j[key]) is not bool:
                raise ValueError(key + " must be boolean")
            j[key] = str(j[key]).lower()
        for key, low, high in (("max_wall", 30, 1500), ("width", 640, 1920),
                               ("height", 360, 1080), ("expected_seed", 0, 2147483647)):
            if type(j[key]) is not int or not low <= j[key] <= high:
                raise ValueError("invalid " + key)
        j.update(specimens[j["specimen"]])
        j["id"] = row["id"]
        j["binding_profile"] = j.get("binding_profile", "reference")
        j["artifact"] = ("ASTROMECHA-camera002-web-" + j["specimen"] + "-" + current_sha
                         if j.get("export") else j["artifact"])
        j["export_run"] = str(os.environ.get("GITHUB_RUN_ID", "0") if j.get("export") else j["export_run"])
        jobs.append(j)
    if not 1 <= len(jobs) <= 13:
        raise ValueError("explicit campaign must have 1..13 jobs (bounded UI repair replays, three tether variants, repeat, and observed archive-crash closure)")
    used = {j["specimen"] for j in jobs}
    if config.get("overhead"):
        used.add("candidate")
    exports = [{"specimen": name, **s} for name, s in specimens.items()
               if name in used and s.get("export")]
    if not exports or len(exports) > 3:
        raise ValueError("campaign requires 1..3 explicit build specimens")
    return {"include": jobs}, {"include": exports}


if __name__ == "__main__":
    config = json.loads((BASE / "campaign-002.json").read_text())
    gameplay, exports = resolve(config, os.environ["GITHUB_SHA"])
    overhead_scenario=config.get("overhead_scenario","overhead")
    if overhead_scenario not in ("overhead","overhead_idle"):
        raise ValueError("unsupported overhead control scenario")
    result = {"gameplay": gameplay, "exports": exports, "overhead": bool(config.get("overhead", False)),
              "overhead_scenario":overhead_scenario,"overhead_label":"idle" if overhead_scenario=="overhead_idle" else "dynamic",
              "candidate_source":config.get("specimens",{}).get("candidate",{}).get("source",os.environ["GITHUB_SHA"])}
    print(json.dumps(result, indent=2))
    with open(os.environ["GITHUB_OUTPUT"], "a") as target:
        for key, value in result.items():
            # GITHUB_OUTPUT scalar strings are already strings. JSON quoting
            # them passes literal quotes into APP_SHA and CLI argument values.
            rendered=value if isinstance(value,str) else json.dumps(value,separators=(",",":"))
            target.write(key+"="+rendered+"\n")
