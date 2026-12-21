extends Node3D
## Ordinary ASTROMECHA application. Historical laboratories remain separate.

const FLIGHT = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const PLAYER_RIG = preload("res://presentation/astromecha/player_rig.gd")
const CAPTURE = preload("res://scenes/astromecha/performance_capture.gd")
const RENDER_LAB = preload("res://presentation/astromecha/render_lab.gd")
const ARM_COURSE = preload("res://scenes/astromecha/arm_laboratory.gd")
const ARM_CONTROLS = preload("res://presentation/astromecha/arms/arm_controls.gd")

const TETHER = preload("res://gameplay/astromecha/flight/traversal_tether.gd")

signal application_ready
var ship: RigidBody3D
var field: Node3D
var rig: Node3D
var capture: Node
var render_lab: Node
var harpoon: Node3D
var arm_controls: Node
var physical_arms: Array[Node3D] = []
var physical_grips: Array[Node3D] = []
var arm_course: Dictionary = {}
var arm_course_target: RigidBody3D
var selected_profile: String = "industrial"
var selected_density: String = "standard"
var ordinary_arm_count: int = 1
var selected_ordinary_arm_course: String = "landing"
var field_seed: int = 1701
var spawn_generation: int = 0
var backend_valid: bool = false
var startup_ms: float = 0.0
var _restart_pending: bool = false

func _ready() -> void:
    var begin: int = Time.get_ticks_usec()
    backend_valid = _authenticate_backend()
    if not backend_valid:
        return
    # Historical regression launch is an explicit arm-free comparison. The
    # cumulative industrial spacecraft carries its real port machinery in the
    # ordinary asteroid field, not only in laboratory initial conditions.
    var arguments: PackedStringArray = OS.get_cmdline_user_args()
    if arguments.has("--legacy-controls") or arguments.has("--astromecha-smoke"):
        ordinary_arm_count = 0
    _create_environment()
    field = FIELD.new()
    field.name = "PhysicalAsteroidField"
    add_child(field)
    field.generate(field_seed, selected_density)
    _spawn_player(selected_profile)
    render_lab = RENDER_LAB.new()
    render_lab.name = "RenderLab"
    render_lab.app = self
    add_child(render_lab)
    capture = CAPTURE.new()
    capture.name = "PerformanceCapture"
    add_child(capture)
    capture.setup(self)
    capture.capture_saved.connect(_capture_finished)
    capture.capture_failed.connect(_capture_failed)
    startup_ms = float(Time.get_ticks_usec() - begin) / 1000.0
    if OS.has_feature("web"):
        var observer: Node = load("res://scenes/astromecha/web_observer.gd").new()
        observer.app = self
        add_child(observer)
    application_ready.emit()
    print("ASTROMECHA_READY ", JSON.stringify({"backend": PhysicsServer3D.get_class(),
        "rapier": str(PhysicsServer3D.call("get_version")), "engine": Engine.get_version_info().string,
        "seed": field_seed, "profile": selected_profile, "density": selected_density,
        "startup_ms": startup_ms, "scene": scene_file_path, "disposition": "DRAFT_HOLD"}))
    for argument: String in OS.get_cmdline_user_args():
        if argument == "--astromecha-harpoon-smoke" and not get_tree().has_meta("traversal_smoke_started"):
            # A single probe compares explicit resets of this ordinary scene.
            get_tree().set_meta("traversal_smoke_started", true)
            var probe: Node = load("res://tests/astromecha/harpoon_traversal_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-fragment-timing-smoke" and not get_tree().has_meta("fragment_timing_smoke_started"):
            get_tree().set_meta("fragment_timing_smoke_started", true)
            var probe: Node = load("res://tests/astromecha/fragment_timing_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-harpoon-wrap-smoke" and not get_tree().has_meta("traversal_wrap_smoke_started"):
            get_tree().set_meta("traversal_wrap_smoke_started", true)
            var probe: Node = load("res://tests/astromecha/harpoon_wrap_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-harpoon-panel-smoke" and not get_tree().has_meta("traversal_panel_smoke_started"):
            get_tree().set_meta("traversal_panel_smoke_started", true)
            var probe: Node = load("res://tests/astromecha/harpoon_panel_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-cumulative-smoke":
            var probe: Node = load("res://tests/astromecha/arms/cumulative_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-arms-recoil-smoke":
            var probe: Node = load("res://tests/astromecha/arms/recoil_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-arms-smoke":
            var probe: Node = load("res://tests/astromecha/arms/application_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-smoke":
            var probe: Node = load("res://tests/astromecha/application_probe.gd").new()
            add_child(probe)
            probe.run(self)
        elif argument == "--astromecha-stress":
            # Release templates launch the ordinary scene; they do not support
            # the editor executable's --script override. Share the same probe
            # with source qualification and exercise this real application field.
            rig.set_automation_enabled(true)
            var stress_probe: Node = load("res://tests/astromecha/asteroid_stress_probe.gd").new()
            add_child(stress_probe)
            stress_probe.run(field)

func _authenticate_backend() -> bool:
    var version: Dictionary = Engine.get_version_info()
    var native_ok: bool = PhysicsServer3D.get_class() == "RapierPhysicsServer3D"
    var version_ok: bool = int(version.major) == 4 and int(version.minor) == 7 and int(version.patch) == 2
    var rapier_ok: bool = native_ok and PhysicsServer3D.has_method("get_version") and str(PhysicsServer3D.call("get_version")) == "0.36.1"
    if native_ok and version_ok and rapier_ok:
        return true
    var layer := CanvasLayer.new()
    add_child(layer)
    var panel := ColorRect.new()
    panel.color = Color(0.016, 0.022, 0.035)
    panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    layer.add_child(panel)
    var label := Label.new()
    label.text = "ASTROMECHA — runtime unavailable\n\nThis candidate requires Godot 4.7.2 and Rapier3D 0.36.1.\nLaunch the complete portable folder with 000PLAY, or use the source launcher.\n\nObserved: %s / %s\n\nNo substitute physics simulation has been started." % [version.string, PhysicsServer3D.get_class()]
    label.position = Vector2(70, 90)
    label.add_theme_font_size_override("font_size", 25)
    layer.add_child(label)
    push_error("ASTROMECHA_BACKEND_REJECTED " + str(version.string) + " / " + PhysicsServer3D.get_class())
    if DisplayServer.get_name() == "headless":
        get_tree().quit(2)
    return false

func _spawn_player(profile_id: String) -> void:
    selected_profile = profile_id
    spawn_generation += 1
    ship = FLIGHT.new()
    ship.name = "PlayerMecha"
    var arm_count: int = int(arm_course.get("arm_count", ordinary_arm_count if profile_id == "industrial" else 0))
    ship.configure(profile_id, {"articulated_arm_count": arm_count, "arm_mass_kg": 1200.0})
    ship.generation = spawn_generation
    ship.position = arm_course.get("ship_position_m", Vector3(0.0, 0.0, 45.0))
    add_child(ship)
    if not arm_course.is_empty():
        ship.linear_velocity = arm_course.get("ship_initial_velocity_m_s", Vector3.ZERO)
    ship.reset_physics_interpolation()
    ship.profile_requested.connect(_request_profile)
    rig = PLAYER_RIG.new()
    rig.name = "PlayerExperience"
    add_child(rig)
    rig.setup(ship, field)
    if arm_count > 0:
        rig.artwork.set_physical_arm_count(arm_count)
        for index in range(arm_count):
            var arm: Node3D = load("res://gameplay/astromecha/arms/physical_arm.gd").new()
            arm.name = "PhysicalArmPort" if index == 0 else "PhysicalArmStarboard"
            add_child(arm)
            if not arm.configure(ship, {"side": -1.0 if index == 0 else 1.0, "generation": spawn_generation, "contact_rack": arm_course.is_empty() or "--contact-rack" in OS.get_cmdline_user_args()}):
                push_error("Arm loadout failed to initialize")
                arm.queue_free()
                continue
            physical_arms.append(arm)
            if is_instance_valid(arm_course_target) and arm_course_target is RigidBody3D:
                arm.track_contact_body(arm_course_target)
            var grip: Node3D = load("res://gameplay/astromecha/arms/physical_grip.gd").new()
            grip.name = "PhysicalGripPort" if index == 0 else "PhysicalGripStarboard"
            add_child(grip)
            grip.configure(arm)
            physical_grips.append(grip)
        if str(rig.settings.control_preset) == "legacy" and not arm_course.is_empty():
            rig._set_mode("manual")
        rig.notify("PHYSICAL PORT ARM — U arm controls, I reach, O grip/release, [ pull, ] push. Main propulsion stays under pilot authority.", 12.0)
    var camera_owned_bodies: Array = []
    for arm: Node3D in physical_arms:
        camera_owned_bodies.append_array(arm.get_bodies())
    rig.camera_controller.set_owned_assembly_bodies(camera_owned_bodies)
    arm_controls = ARM_CONTROLS.new()
    arm_controls.name = "ArmControls"
    add_child(arm_controls)
    arm_controls.setup(self, physical_arms, physical_grips)
    harpoon = TETHER.new()
    harpoon.name = "TraversalTether"
    add_child(harpoon)
    harpoon.configure(self, ship, rig)
    arm_controls.selected_course = str(arm_course.get("scenario", selected_ordinary_arm_course))
    arm_controls.laboratory_reset_requested.connect(request_arm_lab)
    rig.arm_laboratory_requested.connect(request_arm_lab)
    if is_instance_valid(render_lab):
        render_lab.apply_scene_profile()
    if rig.has_signal("reset_requested"):
        rig.connect("reset_requested", _request_field_restart)
    if rig.has_signal("profile_requested"):
        rig.connect("profile_requested", _request_profile)
    if rig.has_signal("capture_requested"):
        rig.connect("capture_requested", _set_capture)

func _request_profile(profile_id: String) -> void:
    if _restart_pending:
        return
    _restart_pending = true
    _respawn_deferred.call_deferred(profile_id, false, selected_density)

func _request_field_restart(density: String = "standard") -> void:
    if _restart_pending:
        return
    _restart_pending = true
    _respawn_deferred.call_deferred(selected_profile, true, density)

func _respawn_deferred(profile_id: String, reset_field: bool, density: String) -> void:
    if is_instance_valid(capture) and capture.active:
        capture.stop_capture()
    # A user-requested reset is a new initial condition, never hidden flight assistance.
    _retire_arms()
    if is_instance_valid(rig):
        remove_child(rig)
        rig.queue_free()
    if is_instance_valid(ship):
        remove_child(ship)
        ship.queue_free()
    if reset_field:
        arm_course.clear()
        arm_course_target = null
        selected_density = density
        field.generate(field_seed, selected_density)
    _spawn_player(profile_id)
    _restart_pending = false

func _retire_arms() -> void:
    if is_instance_valid(harpoon):
        remove_child(harpoon)
        harpoon.queue_free()
    harpoon = null
    # Remove attachments before physical links or hulls. Each reset has a fresh
    # generation and object identity; no old constraint may act on a replacement.
    if is_instance_valid(arm_controls):
        remove_child(arm_controls)
        arm_controls.queue_free()
    arm_controls = null
    for grip: Node3D in physical_grips:
        if is_instance_valid(grip):
            grip.release("assembly_reset")
            remove_child(grip)
            grip.queue_free()
    physical_grips.clear()
    for arm: Node3D in physical_arms:
        if is_instance_valid(arm):
            arm.retire("assembly_reset")
            remove_child(arm)
            arm.queue_free()
    physical_arms.clear()

func request_arm_lab(scenario: String = "landing") -> void:
    if _restart_pending or scenario not in ["landing", "moving", "fragment", "transit", "field", "field_comparison"]:
        return
    _restart_pending = true
    if scenario in ["field", "field_comparison"]:
        ordinary_arm_count = 1 if scenario == "field" else 0
        selected_ordinary_arm_course = scenario
        _respawn_deferred.call_deferred("industrial", true, "standard")
        return
    _start_arm_lab.call_deferred(scenario)

func _start_arm_lab(scenario: String) -> void:
    if is_instance_valid(capture) and capture.active:
        capture.stop_capture()
    get_tree().paused = false
    _retire_arms()
    for item: Node in [rig, ship, field]:
        if is_instance_valid(item):
            remove_child(item)
            item.queue_free()
    field = FIELD.new()
    field.name = "PhysicalAsteroidField"
    add_child(field)
    arm_course = ARM_COURSE.populate(field, scenario)
    arm_course_target = arm_course.target_body
    arm_course.erase("target_body")
    selected_density = "arm_" + scenario
    _spawn_player("industrial")
    _restart_pending = false

func get_arm_course_observation() -> Dictionary:
    var result: Dictionary = arm_course.duplicate(true)
    if is_instance_valid(arm_course_target) and arm_course_target.is_inside_tree():
        result["surface_world_m"] = arm_course_target.hull_transform() * (arm_course.surface_local_m as Vector3)
        result["normal_world"] = arm_course_target.hull_basis() * (arm_course.normal_local as Vector3)
        result["target_body_id"] = arm_course_target.get_instance_id()
        result["target_generation"] = arm_course_target.generation
        result["target_mass_kg"] = arm_course_target.mass
        result["target_velocity_m_s"] = arm_course_target.linear_velocity
        result["target_angular_velocity_rad_s"] = arm_course_target.angular_velocity
        result["support_exists"] = not arm_course_target.get_cell(int(arm_course.support_cell_id)).is_empty()
    return result

func get_arm_assembly_observation(include_bodies: bool = false) -> Dictionary:
    # Lightweight native ledger for browser feedback. Internal arm movement
    # changes hull velocity, so free coast belongs to the complete assembly.
    var bodies: Array = [ship]
    for arm: Node3D in physical_arms:
        if is_instance_valid(arm):
            bodies.append_array(arm.get_bodies())
    var members: Dictionary = {}
    for item: Variant in bodies:
        if is_instance_valid(item) and item is RigidBody3D and item.is_inside_tree() and not item.is_queued_for_deletion():
            members[item.get_instance_id()] = item
    var rows: Array[Dictionary] = []
    var mass_kg: float = 0.0
    var weighted_center := Vector3.ZERO
    var linear := Vector3.ZERO
    var angular := Vector3.ZERO
    var kinetic: float = 0.0
    var native_contact_count: int = 0
    var environment_contact_count: int = 0
    var contacts_observed: bool = not members.is_empty()
    for identity: int in members:
        var body: RigidBody3D = members[identity]
        var rid: RID = body.get_rid()
        # Read transform and velocity from one native observation phase. A
        # render callback can otherwise pair fresh velocity with a cached pose.
        var transform: Transform3D = PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_TRANSFORM)
        var center: Vector3 = transform * body.center_of_mass
        var basis: Basis = transform.basis.orthonormalized()
        var tensor: Basis = basis * Basis.from_scale(body.inertia) * basis.transposed()
        var velocity: Vector3 = PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
        var spin: Vector3 = PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
        var p: Vector3 = body.mass * velocity
        var l: Vector3 = center.cross(p) + tensor * spin
        var energy: float = 0.5 * body.mass * velocity.length_squared() + 0.5 * spin.dot(tensor * spin)
        var direct: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(rid)
        var body_contact_count: int = direct.get_contact_count() if direct != null else -1
        var body_environment_count: int = 0
        var contact_ids: Array[int] = []
        if direct == null:
            contacts_observed = false
        else:
            native_contact_count += body_contact_count
            for contact in range(body_contact_count):
                var other: int = direct.get_contact_collider_id(contact)
                if not contact_ids.has(other):
                    contact_ids.append(other)
                # Unknown collider identities are conservatively external.
                if not members.has(other):
                    body_environment_count += 1
            environment_contact_count += body_environment_count
        mass_kg += body.mass
        weighted_center += center * body.mass
        linear += p
        angular += l
        kinetic += energy
        rows.append({"id": identity, "rid_id": rid.get_id(), "name": str(body.name),
            "is_mech_assembly": true, "mass_kg": body.mass,
            "position_m": transform.origin, "center_world_m": center,
            "orientation_xyzw": basis.get_rotation_quaternion(), "inertia_world_kg_m2": tensor,
            "linear_velocity_m_s": velocity, "angular_velocity_rad_s": spin,
            "linear_momentum_ns": p, "angular_momentum_world_nms": l, "kinetic_energy_j": energy,
            "native_contacts_observed": direct != null, "native_contact_count": body_contact_count,
            "environment_contact_count": body_environment_count, "contact_body_ids": contact_ids})
    var active_grips: int = 0
    for grip: Node3D in physical_grips:
        if is_instance_valid(grip) and bool(grip.active):
            active_grips += 1
    var result: Dictionary = {"physics_tick": Engine.get_physics_frames(), "body_ids": members.keys(),
        "total_mass_kg": mass_kg, "center_of_mass_world_m": weighted_center / maxf(mass_kg, 0.001),
        "linear_momentum_ns": linear, "angular_momentum_world_nms": angular, "kinetic_energy_j": kinetic,
        "active_grips": active_grips, "native_contacts_observed": contacts_observed,
        "native_contact_count": native_contact_count, "environment_contact_count": environment_contact_count,
        "external_linear_impulse_ns": ship.cumulative_control_impulse_n_s + rig.tool.cumulative_shooter_recoil_ns,
        "external_angular_impulse_world_nms": ship.cumulative_control_world_angular_impulse_nm_s + rig.tool.cumulative_shooter_world_angular_impulse_nms,
        "external_impulse_scope": "mech assembly only: positioned thrusters and actual shooter recoil; arm joints and motors are internal; material contact/grip exchange is excluded and must be absent for free coast",
        "contact_measurement": "native Rapier direct-state contact points on hull and all links; internal assembly identities excluded from environment count",
        "sampling_phase": "native_physics_server_transform_and_velocity"}
    if include_bodies:
        result["bodies"] = rows
    return result

func get_arm_physics_observation() -> Dictionary:
    # Opt-in research only. A closed material system includes every retained
    # fragment and counts the hull once even when multiple arms are installed.
    var bodies: Array = [ship]
    var assembly: Dictionary = get_arm_assembly_observation(true)
    var assembly_rows: Dictionary = {}
    for row: Dictionary in assembly.bodies:
        assembly_rows[int(row.id)] = row
    assembly.erase("bodies")
    var arm_rows: Array[Dictionary] = []
    for index in range(physical_arms.size()):
        var arm: Node3D = physical_arms[index]
        if not is_instance_valid(arm):
            continue
        bodies.append_array(arm.get_bodies())
        arm_rows.append({"arm": arm.snapshot(),
            "grip": physical_grips[index].snapshot() if index < physical_grips.size() and is_instance_valid(physical_grips[index]) else {}})
    if is_instance_valid(field):
        bodies.append_array(field.bodies)
    var rows: Array[Dictionary] = []
    var seen: Dictionary = {}
    var total_mass: float = 0.0
    var weighted_center := Vector3.ZERO
    var linear := Vector3.ZERO
    var angular := Vector3.ZERO
    var kinetic: float = 0.0
    for item: Variant in bodies:
        if not is_instance_valid(item) or not item is RigidBody3D or not item.is_inside_tree() or item.is_queued_for_deletion():
            continue
        var body: RigidBody3D = item
        var identity: int = body.get_instance_id()
        if seen.has(identity):
            continue
        seen[identity] = true
        if assembly_rows.has(identity):
            var assembly_row: Dictionary = assembly_rows[identity]
            total_mass += float(assembly_row.mass_kg)
            weighted_center += (assembly_row.center_world_m as Vector3) * float(assembly_row.mass_kg)
            linear += assembly_row.linear_momentum_ns
            angular += assembly_row.angular_momentum_world_nms
            kinetic += float(assembly_row.kinetic_energy_j)
            rows.append(assembly_row)
            continue
        # Material bodies explicitly publish their principal inertia frame and
        # custom COM after reconstruction. Observe that same native frame as
        # their native velocity, including synchronous fracture transactions.
        var native_transform: Transform3D = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM)
        var center: Vector3 = native_transform * body.center_of_mass
        var basis: Basis = native_transform.basis.orthonormalized()
        var tensor: Basis = basis * Basis.from_scale(body.inertia) * basis.transposed()
        var velocity: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
        var spin: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
        var p: Vector3 = body.mass * velocity
        var l: Vector3 = center.cross(p) + tensor * spin
        var energy: float = 0.5 * body.mass * velocity.length_squared() + 0.5 * spin.dot(tensor * spin)
        total_mass += body.mass
        weighted_center += center * body.mass
        linear += p
        angular += l
        kinetic += energy
        rows.append({"id": identity, "rid_id": body.get_rid().get_id(), "name": str(body.name), "is_mech_assembly": false,
            "mass_kg": body.mass, "position_m": native_transform.origin, "center_world_m": center,
            "orientation_xyzw": basis.get_rotation_quaternion(), "inertia_world_kg_m2": tensor,
            "linear_velocity_m_s": velocity, "angular_velocity_rad_s": spin,
            "linear_momentum_ns": p, "angular_momentum_world_nms": l, "kinetic_energy_j": energy})
    return {"arms": arm_rows, "assembly": assembly,
        "closed_system": {"bodies": rows, "total_mass_kg": total_mass,
            "center_of_mass_world_m": weighted_center / maxf(total_mass, 0.001),
            "linear_momentum_ns": linear, "angular_momentum_world_nms": angular, "kinetic_energy_j": kinetic},
        "external_linear_impulse_ns": ship.cumulative_control_impulse_n_s + rig.tool.cumulative_shooter_recoil_ns + field.accumulated_tool_impulse_ns,
        "external_angular_impulse_world_nms": ship.cumulative_control_world_angular_impulse_nm_s + rig.tool.cumulative_shooter_world_angular_impulse_nms + field.accumulated_tool_angular_impulse_nms,
        "tool_shooter_impulse_ns": rig.tool.cumulative_shooter_recoil_ns,
        "tool_material_impulse_ns": field.accumulated_tool_impulse_ns,
        "external_impulse_scope": "positioned spacecraft thrusters plus actual shooter and material tool impulses; valid collinear hits cancel, misses remain external; fracture is internal"}

func _set_capture(enabled: bool) -> void:
    if not is_instance_valid(capture):
        return
    if enabled:
        capture.start_capture()
        if rig.has_method("set_capture_state"):
            rig.set_capture_state(true, "Recording frame and physics timing; F9 to save")
    else:
        capture.stop_capture()

func _capture_finished(_path: String, _summary: Dictionary) -> void:
    if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
        var bridge: Object = Engine.get_singleton("JavaScriptBridge")
        var window: Variant = bridge.call("get_interface", "window")
        var csv_path: String = str(_summary.get("files", {}).get("csv", ""))
        window.astromechaCapture(FileAccess.get_file_as_string(_path), FileAccess.get_file_as_string(csv_path), _path.get_file().get_basename())
        if is_instance_valid(rig):
            rig.set_capture_state(false, "Capture prepared. Release pointer and download JSON / CSV from the browser toolbar.")
        return
    if is_instance_valid(rig) and rig.has_method("set_capture_state"):
        rig.set_capture_state(false, "Capture saved. Open captures from the Flight Console.")

func _capture_failed(message: String) -> void:
    if is_instance_valid(rig) and rig.has_method("set_capture_state"):
        rig.set_capture_state(false, "Capture could not be saved: " + message)

func _create_environment() -> void:
    var environment_node := WorldEnvironment.new()
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.008, 0.012, 0.024)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.27, 0.34, 0.46)
    environment.ambient_light_energy = 0.62
    environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    var sky := Sky.new()
    var material := ShaderMaterial.new()
    var shader := Shader.new()
    shader.code = """shader_type sky;
float hash21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void sky() {
    vec3 d = normalize(EYEDIR);
    vec3 ad = abs(d);
    vec2 uv;
    float face;
    if (ad.x > ad.y && ad.x > ad.z) { uv = d.yz / ad.x; face = sign(d.x); }
    else if (ad.y > ad.z) { uv = d.xz / ad.y; face = 3.0 * sign(d.y); }
    else { uv = d.xy / ad.z; face = 5.0 * sign(d.z); }
    vec2 grid = uv * 360.0;
    vec2 cell = floor(grid);
    vec2 local = fract(grid) - 0.5;
    float seed = hash21(cell + vec2(face * 113.0, face * 47.0));
    float stars = step(0.9990, seed) * (1.0 - smoothstep(0.04, 0.36, length(local)));
    float band = pow(max(0.0, 1.0 - abs(dot(d, normalize(vec3(0.28, 0.92, -0.28))))), 13.0);
    float cloud = 0.55 + 0.2*sin(d.x*17.0+d.y*8.0) + 0.15*sin(d.z*29.0-d.x*13.0);
    vec3 base = vec3(0.006, 0.010, 0.023) + band * cloud * vec3(0.004, 0.006, 0.010);
    vec3 star_color = mix(vec3(0.48,0.65,0.88),vec3(0.93,0.78,0.57),hash21(cell+7.0));
    COLOR = base + stars * star_color * (0.65 + seed * 0.35);
}"""
    material.shader = shader
    sky.sky_material = material
    sky.process_mode = Sky.PROCESS_MODE_QUALITY
    sky.radiance_size = Sky.RADIANCE_SIZE_64
    environment.sky = sky
    environment_node.environment = environment
    add_child(environment_node)
    var key := DirectionalLight3D.new()
    key.name = "WarmDistantSun"
    key.light_color = Color(1.0, 0.85, 0.66)
    key.light_energy = 2.1
    key.rotation_degrees = Vector3(-27.0, -32.0, 0.0)
    key.shadow_enabled = true
    key.directional_shadow_max_distance = 280.0
    key.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
    key.shadow_bias = 0.10
    key.shadow_normal_bias = 4.0
    add_child(key)
    var rim := DirectionalLight3D.new()
    rim.name = "ColdReflectedRim"
    rim.light_color = Color(0.35, 0.55, 0.86)
    rim.light_energy = 0.65
    rim.rotation_degrees = Vector3(18.0, 140.0, 0.0)
    rim.shadow_enabled = false
    add_child(rim)

func get_application_state() -> Dictionary:
    return {"backend_valid": backend_valid, "profile": selected_profile,
        "density": selected_density, "seed": field_seed, "generation": spawn_generation,
        "startup_ms": startup_ms, "field": field.get_stats() if is_instance_valid(field) else {},
        "flight": ship.get_telemetry() if is_instance_valid(ship) else {},
        "arms": arm_controls.snapshot() if is_instance_valid(arm_controls) else {},
        "arm_course": get_arm_course_observation()}
