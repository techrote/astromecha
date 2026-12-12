# Vellen Reclamation Corp. · V-63 Bramble production packet

**Draft / HOLD.** Original legless industrial salvage actor. [Recovered game foundation](https://github.com/techrote/astromecha/tree/bffbec9367ed7c1b5cc8e444d320a2b7406580be). Visual study from owner-supplied concept; reference is not included, and hidden surfaces/dimensions are design assumptions. This packet is for the art lane, not a simulation or game change.

## Read the silhouette first

- Near/front: keep the cab low and a little wider than tall, thick slanted brow over deep amber glazing, and a lit narrow lower lip. Include orange field replacement patches on the removable cheeks and utility rails. Negative space hangs beneath the cab; no hip, knee, walking feet or human lower body.
- Side: short central pressure cage, two belly-flank pivots and low rails; payloads hang visibly off socket blocks rather than emerging from the skin. The drill is the long dark silhouette by default; the opposing grapple is broad with a split jaw. Use taper and ribs, not a rectangular tube for every joint.
- Rear (inferred): two independently vectored bell housings, metal bell throats and socket backing plates; retain sight of the bus and cross-brace after one bell comes off. Give the cage a distinct shape and hard stops so it does not just look like an unfinished substitute hull.

## Construction and game breakup

Use metres, Blender +Y forward/+Z up and show the equivalent Godot -Z forward/+Y up on export. Keep ActorRoot authored at neutral structural datum; separate display art from physical authority, set no mass or thrust in asset data. Final dimensions follow game team. Start visual bay ratios around 1.25 cab widths per bell-pair width, tool mount centers approximately half a cab width either side. Choose hard points for silhouette clearance before final measurements.

| Group | Art articulation | Detach/reveal |
|---|---|---|
| Pressure cage & bus | retained body | capped structural shell with stub plugs, manifold and visible cross-members |
| L/R warning cheek and belly repair panel | static mounts | separate closed plates; unpainted bolt lands and worn seams behind |
| Cab hatch | one hinge with closed/open keyed states | frame and sill stay continuous under hatch; seals stay on correct side |
| L/R arm chassis | shoulder yaw and pitch, elbow flex | socket/cover remains; only attached tool follows chassis on detachment |
| Drill cartridge / utility grapple cartridge | spinner; symmetric or differential jaws | standardized visual bay, each cartridge closed with exposed mounting face |
| L/R nozzle assembly | distinct two-axis gimbal and bell visual | one closed group per nozzle with object/pivot stable across poses |

Ship the salvage Driller/Grapple loadout and one explicit swap: replace the drill with a short broad scoop or grab carriage. Let it make room for the opposite arm, not change the silhouette into a new hull. Use large-grain dark gunmetal, selective amber glass, repaired orange and dull brass on service fittings. A worn jaw edge lights up; a scratched flat behind the panel should not outshine the panel. Keep small chips cosmetic, not collision or rigid bodies.

Proxy suggestions only: rounded pressure-cage hull as few convex shapes, separate simple convex bell/arm groups; one convex mesh or box/capsule per removable cap at game distance. Drill and jaws can share coarse paired proxies in closed pose, separate only if interaction requires it. Visual meshes and exact dimensions come from the first asset. Do not add proxy node names that imply collision is wired.

## Inspect before handing to integration

Review frame 1 neutral; frame 24 opposing nozzle pitch/yaw; frame 48 working grapple and open hatch; frame 72 alternate payload; frame 96 rear three-quarter with both cheeks and one nozzle off; frame 120 one arm group gone so pressure cage reads on its own. Validate closed detachable meshes and exposed caps, gimbal/jaw clearance, and overlap across poses. Check scale and axes by displaying front, rear and underside. Confirm GLB has separate named nodes plus transforms; compare world-space module pose before and after unparenting at an articulated pose (no teleport or mirrored basis). Test actual importer before reporting success.

At a gameplay breakpoint, snapshot the module's final world transform before switching representation. At any instant one and only one of attached visual or detached debris visual may be shown; a child payload travels with its parent unless explicitly detached first. A missing cheek or work assembly should reveal its genuine mount, not a second full copy of the hull. The animation is not physical authority. No Blender source, GLB, collision behavior, break force, or game import was run as part of this prep.
