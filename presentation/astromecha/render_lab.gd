extends Node
## Presentation-only, reversible settings. Never owns a camera, collider or simulation.
const PROFILES := ["standard", "fast", "laboratory", "shadows-off", "half-scale", "single-light", "laboratory-batched", "laboratory-vertex", "laboratory-audio-off", "diagnostic-hud-hidden", "diagnostic-minimal", "laboratory-nearest"]
const USER_PROFILES := ["standard", "fast", "laboratory"]
const SCALES := [1.0, 0.75, 0.5, 0.375, 0.25]
var app: Node
var profile: String = "standard"
var scale: float = 1.0
var telemetry_stride: int = 1 # Preserve candidate C's full physics-tick observation by default.
var measuring: bool = false
var key_light: DirectionalLight3D
var rim_light: DirectionalLight3D
var original_shadow: bool
var original_rim: bool
var original_scale: float
var original_mode: int
var frames: Array = []
var drops: int = 0
var pre_draw_us: int = -1
var adapter: Dictionary = {}
var projection_check: Dictionary = {}
var _scene_generation: int = -1
var _original_camera_mask: int = 0
var _original_hud_visible: bool = true
var _vertex_active: bool = false
var _audio_disabled: bool = false
var _hud_hidden: bool = false
var _world_hidden: bool = false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	key_light = app.get_node("WarmDistantSun") as DirectionalLight3D
	rim_light = app.get_node("ColdReflectedRim") as DirectionalLight3D
	original_shadow = key_light.shadow_enabled
	original_rim = rim_light.visible
	original_scale = get_viewport().scaling_3d_scale
	original_mode = get_viewport().scaling_3d_mode
	scale = original_scale
	var requested: String = "standard"
	var override_scale: float = -1.0
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--render-profile="):
			requested = arg.get_slice("=", 1)
		elif arg.begins_with("--render-scale="):
			override_scale = arg.get_slice("=", 1).to_float()
		elif arg == "--render-measure":
			measuring = true
		elif arg == "--render-telemetry=off":
			telemetry_stride = 0
		elif arg == "--render-telemetry=low":
			telemetry_stride = 12
		elif arg == "--render-telemetry=high":
			telemetry_stride = 1
	if requested != "standard" or override_scale > 0.0:
		apply_profile(requested, override_scale)
	if measuring:
		adapter = {"name": RenderingServer.get_video_adapter_name(),
			"vendor": RenderingServer.get_video_adapter_vendor(),
			"api": RenderingServer.get_video_adapter_api_version(),
			"method": RenderingServer.get_current_rendering_method(),
			"driver": RenderingServer.get_current_rendering_driver_name()}
		RenderingServer.frame_pre_draw.connect(_pre_draw)
		RenderingServer.frame_post_draw.connect(_post_draw)

func _projection() -> Array:
	var camera: Camera3D = app.rig.get_camera()
	var viewport_size: Vector2 = camera.get_viewport().get_visible_rect().size
	var rays: Array = []
	for x: float in [0.15, 0.5, 0.85]:
		for y: float in [0.15, 0.5, 0.85]:
			var point: Vector2 = viewport_size * Vector2(x, y)
			rays.append([camera.project_ray_origin(point), camera.project_ray_normal(point)])
	return [viewport_size, rays]

func apply_profile(requested: String, override_scale: float = -1.0) -> void:
	if requested not in PROFILES:
		push_warning("Unknown ASTROMECHA render profile: " + requested)
		return
	var before: Array = _projection()
	profile = requested
	scale = original_scale
	if profile == "fast":
		scale = 0.75
	elif profile in ["half-scale"] or _is_laboratory_profile():
		scale = 0.5
	if override_scale in SCALES:
		scale = override_scale
	var viewport: Viewport = get_viewport()
	# Camera and CanvasLayer stay in original coordinate space.
	viewport.scaling_3d_mode = original_mode if profile == "standard" and scale == original_scale else Viewport.SCALING_3D_MODE_BILINEAR
	if profile == "laboratory-nearest":
		viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_NEAREST
	viewport.scaling_3d_scale = scale
	key_light.shadow_enabled = original_shadow and not _is_laboratory_profile() and profile not in ["fast", "shadows-off"]
	rim_light.visible = original_rim and not _is_laboratory_profile() and profile != "single-light"
	apply_scene_profile()
	var after: Array = _projection()
	var max_origin_error: float = 0.0
	var max_direction_error: float = 0.0
	for index in range(9):
		max_origin_error = maxf(max_origin_error, before[1][index][0].distance_to(after[1][index][0]))
		max_direction_error = maxf(max_direction_error, before[1][index][1].distance_to(after[1][index][1]))
	projection_check = {"same_viewport": before[0] == after[0],
		"max_ray_origin_error_m": max_origin_error, "max_ray_direction_delta": max_direction_error}
	if app.rig.menu_open and is_instance_valid(app.rig.hud):
		app.rig.hud.state["settings"] = app.rig.get_effective_settings()
		app.rig.hud._sync_options()
	print("ASTROMECHA_RENDER_PROFILE ", JSON.stringify(snapshot()))

func _is_laboratory_profile() -> bool:
	return profile.begins_with("laboratory") or profile.begins_with("diagnostic-")

# Separate experimental render costs. Diagnostic profiles are deliberately NOT playable representations.
func apply_scene_profile() -> void:
	if not is_instance_valid(app.rig) or not is_instance_valid(app.rig.artwork):
		return
	var camera: Camera3D = app.rig.get_camera()
	if _scene_generation != app.spawn_generation:
		_scene_generation = app.spawn_generation
		_original_camera_mask = camera.cull_mask
		_original_hud_visible = app.rig.hud.visible
		_audio_disabled = false
		_hud_hidden = false
		_world_hidden = false
	app.rig.artwork.set_render_batching(profile == "laboratory-batched")
	var vertex: bool = profile == "laboratory-vertex"
	# Transient runtime presentation flag used only by material constructors.
	ProjectSettings.set_setting("astromecha/lab_vertex_materials", vertex)
	if vertex or _vertex_active:
		_update_material_lighting(app.field, vertex)
		if "physical_arms" in app:
			for arm: Node3D in app.physical_arms:
				if is_instance_valid(arm):
					_update_material_lighting(arm, vertex)
		if app.rig.artwork.render_batch_receipt().placeholder:
			_update_material_lighting(app.rig.artwork, vertex)
	_vertex_active = vertex
	var audio_off: bool = profile == "laboratory-audio-off"
	if audio_off != _audio_disabled:
		app.rig.machinery_audio.set_lab_synthesis_enabled(not audio_off)
		_audio_disabled = audio_off
	var hud_hidden: bool = profile in ["diagnostic-hud-hidden", "diagnostic-minimal"]
	if hud_hidden != _hud_hidden:
		app.rig.hud.visible = false if hud_hidden else _original_hud_visible
		_hud_hidden = hud_hidden
	var world_hidden: bool = profile == "diagnostic-minimal"
	if world_hidden != _world_hidden:
		camera.cull_mask = 0 if world_hidden else _original_camera_mask
		_world_hidden = world_hidden

func _update_material_lighting(root: Node, vertex: bool) -> void:
	for child: Node in root.find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = child as MeshInstance3D
		_update_material(part.material_override, vertex)
		if part.mesh != null:
			for index: int in range(part.mesh.get_surface_count()):
				_update_material(part.get_surface_override_material(index), vertex)

func _update_material(material: Material, vertex: bool) -> void:
	if material is StandardMaterial3D:
		var standard: StandardMaterial3D = material as StandardMaterial3D
		# Preserve explicitly emissive/unshaded propulsion effects.
		if standard.shading_mode != BaseMaterial3D.SHADING_MODE_UNSHADED:
			standard.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX if vertex else BaseMaterial3D.SHADING_MODE_PER_PIXEL

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		if key == KEY_K:
			var next_index: int = (USER_PROFILES.find(profile) + 1) % USER_PROFILES.size()
			apply_profile(USER_PROFILES[next_index])
		elif key == KEY_L:
			var next_index: int = (SCALES.find(scale) + 1) % SCALES.size()
			apply_profile(profile, SCALES[next_index])
		else:
			return
		app.rig.notify("Render: %s / %.1f%% world scale (K profile, L scale)" % [profile, scale * 100.0])
		get_viewport().set_input_as_handled()

func _pre_draw() -> void:
	pre_draw_us = Time.get_ticks_usec()

func _post_draw() -> void:
	if frames.size() >= 2048:
		drops += 1
		return
	var now: int = Time.get_ticks_usec()
	# CPU-side engine completion, not GPU completion or unique displayed frames.
	frames.append([now, Engine.get_physics_frames(), now - pre_draw_us if pre_draw_us >= 0 else -1,
		get_tree().paused, app.spawn_generation])
	pre_draw_us = -1

func take_batch() -> Dictionary:
	var result: Dictionary = {"frames": frames, "drops_total": drops}
	frames = []
	return result

func snapshot() -> Dictionary:
	var viewport: Viewport = get_viewport()
	var size: Vector2 = viewport.get_visible_rect().size
	var result: Dictionary = {"profile": profile, "requested_scale": scale,
		"scale_readback": viewport.scaling_3d_scale, "viewport": [size.x, size.y],
		"shadows": key_light.shadow_enabled, "rim": rim_light.visible,
		"telemetry_stride": telemetry_stride, "measuring": measuring,
		"projection_check": projection_check, "adapter": adapter,
		"physics_hz": Engine.physics_ticks_per_second,
		"scaling_mode": viewport.scaling_3d_mode,
		"vertex_lighting": _vertex_active, "audio_synthesis": not _audio_disabled,
		"hud_visible": not _hud_hidden, "world_visible": not _world_hidden,
		"diagnostic_only": profile.begins_with("diagnostic-")}
	if is_instance_valid(app.rig) and is_instance_valid(app.rig.artwork):
		result["batching"] = app.rig.artwork.render_batch_receipt()
	if measuring:
		result["draw_calls"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		result["primitives"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		result["objects"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_OBJECTS_IN_FRAME)
	return result

func _exit_tree() -> void:
	if _vertex_active:
		ProjectSettings.set_setting("astromecha/lab_vertex_materials", false)
	if measuring:
		RenderingServer.frame_pre_draw.disconnect(_pre_draw)
		RenderingServer.frame_post_draw.disconnect(_post_draw)
