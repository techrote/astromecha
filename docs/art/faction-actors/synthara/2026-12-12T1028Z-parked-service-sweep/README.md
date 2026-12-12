# Hiveframe parked-service fixture · half-frame whole-actor sweep

Read-only on the [artist’s exact parked-flower service Blender file](https://github.com/techrote/astromecha/commit/5c56e80d0fbb83631172fa994c900327732681e0), blob `c9f1d8ea3da56adb2f181403984957f10f75ac7e`. Checked 267 half-frame samples from 1–134 using evaluated visible mesh surfaces: eight moving cassette meshes against 118 retained/parked meshes, including all 16 flower meshes. Inactive stock-bank duplicate was not visible. Every considered fixed transform stayed byte-equal across the sample sequence.

**Contacts at frames 1.0–10.0 and 125.0–134.0; clear from 10.5 to 124.5 inclusive.** The capsule or keyed terminal touches saddle and diaphragm meshes. No contacts with the parked flower. At the stored parked/open geometry, a synthetic +Y .32 m offset from the seat produces eight contact pairs. The rest contact set is not a failure of the later parked path; neither is it safe to release the whole cassette from frame 1 as if nothing retains it. Next distinguish rigid locks from compressible material and give the capsule or keyed terminal enough initial clearance before re-running. Not continuous physics, collider or gameplay evidence.

[Probe](sweep.py) · [full receipt](sweep.json). With Blender 4.3.2 run `blender -b source.blend -t 4 --python-exit-code 1 --python sweep.py`. No artist or game file changes.
