"""Resolve bounded explicit campaign selections for research-branch pushes."""
import json, os, re
from pathlib import Path
root=Path(__file__).resolve().parents[3]
base=root/"tests/astromecha/gameplay_scenarios"
defs=json.loads((base/"initial.json").read_text())
config=json.loads((base/"campaign.json").read_text())
if os.environ.get("EVENT")=="workflow_dispatch":
    chosen=os.environ.get("INPUT_CAMPAIGN") or "full"
    scenarios=list(defs) if chosen=="full" else [chosen]
    config={"source":os.environ["INPUT_SOURCE"],"export_run":os.environ["INPUT_EXPORT_RUN"],
            "jobs":[{"id":s,"scenario":s,"browser":os.environ["INPUT_BROWSER"],
                     "record":os.environ["INPUT_RECORD"]=="true",
                     "max_wall":int(os.environ["INPUT_MAX_WALL"])} for s in scenarios]}
if not re.fullmatch("[0-9a-f]{40}",config["source"]):raise ValueError("full source SHA required")
if not re.fullmatch("[0-9]+",str(config["export_run"])):raise ValueError("numeric export run required")
jobs=[];ids=set()
for row in config["jobs"]:
    j={"source":config["source"],"export_run":str(config["export_run"]),"browser":"chromium",
       "record":True,"max_wall":900,"width":1280,"height":720,"expected_seed":1701,**row}
    if not re.fullmatch("[a-z0-9-]{1,40}",j["id"]) or j["id"] in ids:raise ValueError("invalid/duplicate job id")
    ids.add(j["id"])
    if j["scenario"] not in defs or j["browser"] not in ("chromium","firefox"):raise ValueError("invalid scenario/browser")
    if not isinstance(j["record"],bool):raise ValueError("record must be boolean")
    for key,lo,hi in [("max_wall",30,1200),("width",640,1920),("height",360,1080),("expected_seed",0,2147483647)]:
        if type(j[key]) is not int or not lo<=j[key]<=hi:raise ValueError("invalid "+key)
    j["record"]="true" if j["record"] else "false"
    jobs.append(j)
if not 1<=len(jobs)<=8:raise ValueError("campaign must contain 1..8 jobs")
matrix=json.dumps({"include":jobs},separators=(",",":"))
print(matrix)
with open(os.environ["GITHUB_OUTPUT"],"a") as dest:dest.write("matrix="+matrix+"\n")
