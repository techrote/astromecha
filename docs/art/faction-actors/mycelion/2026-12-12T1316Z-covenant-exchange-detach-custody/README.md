# Covenant · redesigned ExchangePod custody

Exact [artist profile revision](https://github.com/techrote/astromecha/commit/f88ff5e9f90145e91a9f78ba78e50a533e894d93), SHA-256 `01c35667dcb77dabcbf9f821394414128c3e8c2ddd2ec7c2142cf5bac41de487`. In Blender 4.3.2 at frame 29, detached the ExchangePod root on an unsaved copy while preserving its world matrix. All **33** visible descendant mesh world matrices are unchanged, including the 14 new rail additions. The remaining 217 actor meshes and the detached 33 are disjoint and exhaust the former visible set. BMesh reports zero nonmanifold edges on all 33 original editable pod meshes. This is ownership/topology evidence for one pose, not inter-part clearance, a cap-separation sweep or a runtime debris claim. Next exercise the full release path with actual new rail extent, then export and compare material under matched cameras.

[Audit script](pod_audit.py) · [individual records](pod-audit.json). No artist source edited.

- `pod_audit.py`: `bdd9ddbadd679d07b5fee0093e3b5e2cc9501156`
- `pod-audit.json`: `1a2628d4223db1c628c2000fbe0b8be6943b1941`
