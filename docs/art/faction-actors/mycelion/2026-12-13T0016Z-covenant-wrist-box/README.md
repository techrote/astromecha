# Covenant wrist: asymmetric insertion witness

[Exact artist GLB](https://github.com/techrote/astromecha/commit/64ce18de18483c09045c46331b014b70c8ecd2f2), blob `d6980a49f53b1d4aeca32dc2403432607fc4b8cf`. [Previous sphere run](https://github.com/techrote/astromecha/commit/e7a6cd9c7be9977782149a4b8d70d1b335a0d4b6). Retain original socket and convert the generic sphere proxy to two wrist-aligned anisotropic boxes. Keep the manual jaw/wrist phase combinations frozen and translate 120 mm on each of four wrist-local approaches, sampled every 4 mm. Omitted meshes are beyond the broadphase distance from the anchor; that cutoff includes the path plus worst box radius.

| Full dimensions (mm), wrist-local X/Y/Z | Sampled contact paths (of 300) |
|---|---:|
| 28×60×36 | 0 |
| 54×60×40 | 0 |
| 90×92×90 adverse control | 156 |

27,900 witnesses across 75 poses. The oversize control meets a jaw on 75 rear, 27 front, 27 upper and 27 lower paths. Box surface overlap plus sample containment witnesses, not an independently certified continuous clearance. Mesh, socket, clips and engine unchanged. A wrist-aligned prop within the tested broad envelope merits its own geometry run, but no claim about twist during insertion, approach outside 120 mm, live articulated clearance, game physics, or true collider acceptance. [Reproduce](box.py) with pinned GLB as `covenant-socket.glb`; [full metrics](box.json).
