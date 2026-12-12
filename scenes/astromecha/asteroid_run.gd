extends Node3D
## Ordinary ASTROMECHA application. Historical laboratories remain separate.

const FLIGHT = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const PLAYER_RIG = preload("res://presentation/astromecha/player_rig.gd")
const CAPTURE = preload("res://scenes/astromecha/performance_capture.gd")
const RENDER_LAB = preload("res://presentation/astromecha/render_lab.gd")

signal application_ready
var ship: RigidBody3D
var field: Node3D
var rig: Node3D
var capture: Node
var render_lab: Node
var selected_profile: String = "industrial"
var selected_density: String = "standard"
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
        if argument == "--astromecha-smoke":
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
    ship.configure(profile_id)
    ship.generation = spawn_generation
    ship.position = Vector3(0.0, 0.0, 45.0)
    add_child(ship)
    ship.reset_physics_interpolation()
    ship.profile_requested.connect(_request_profile)
    rig = PLAYER_RIG.new()
    rig.name = "PlayerExperience"
    add_child(rig)
    rig.setup(ship, field)
    if is_instance_valid(render_lab):
        render_lab.apply_artwork_profile()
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
    if is_instance_valid(rig):
        remove_child(rig)
        rig.queue_free()
    if is_instance_valid(ship):
        remove_child(ship)
        ship.queue_free()
    if reset_field:
        selected_density = density
        field.generate(field_seed, selected_density)
    _spawn_player(profile_id)
    _restart_pending = false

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
        "flight": ship.get_telemetry() if is_instance_valid(ship) else {}}
