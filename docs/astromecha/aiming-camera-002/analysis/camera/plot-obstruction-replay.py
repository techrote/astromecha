"""Plot preserved native same-pose obstruction replays.
Usage: python plot-obstruction-replay.py OLD_JSON CORRECTED_JSON OUTPUT_PNG
Decompress .json.gz files before use.
"""
from pathlib import Path
import argparse,json,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ap=argparse.ArgumentParser();ap.add_argument('old_json',type=Path);ap.add_argument('corrected_json',type=Path);ap.add_argument('output_png',type=Path);args=ap.parse_args();args.output_png.parent.mkdir(parents=True,exist_ok=True)
old=json.loads(args.old_json.read_text());new=json.loads(args.corrected_json.read_text())
fig,ax=plt.subplots(4,1,figsize=(12,10),sharex=True)
for d,label,color in [(old,'Original7d replay','#b32b3e'),(new,'Corrected C mechanism replay','#00759b')]:
 r=d['samples'];t=np.array([x['time'] for x in r]);ax[0].plot(t,[x['lag'] for x in r],label=label,color=color);ax[1].plot(t,[x['near_clearance'] for x in r],color=color);ax[2].plot(t,[x['envelope_fraction'] for x in r],color=color);ax[3].plot(t,[x['separation'] for x in r],color=color)
ax[0].set_ylabel('Actual camera-to-nominal\noffset (m)');ax[0].legend();ax[1].set_ylabel('Conservative model near\nclearance (m)');ax[1].axhline(0,color='black',lw=.8);ax[2].set_ylabel('Visible projected\nenvelope fraction');ax[3].set_ylabel('Actual camera–hull\nseparation (m)');ax[3].set_xlabel('Recorded craft simulation time (s)')
for a in ax:a.grid(alpha=.25);a.set_xlim(45,165)
fig.suptitle('Obstruction correction: same5,643 recorded hull/orbit poses in actual Rapier field\nBounded tangent sliding restores framing while angular orientation remains prescribed',fontsize=14)
fig.text(.012,.01,'Diagnostic prescribed-pose replay, not ordinary-input gameplay. AABB+tool-sweep envelope is conservative, not a silhouette. Centre-line ray clear in both cases.',fontsize=9);fig.tight_layout(rect=(0,.04,1,.935));fig.savefig(args.output_png,dpi=165);plt.close(fig)
