extends Node
## Presentation-only, reversible settings. Never owns a camera, collider or simulation.
const PROFILES := ["standard", "fast", "laboratory", "shadows-off", "half-scale", "single-light", "laboratory-batched"]
const USER_PROFILES := ["standard", "fast", "laboratory"]
const SCALES := [1.0, 0.75, 0.5, 0.375, 0.25]
var app: Node
var profile: String = "standard"
var scale: float = 1.0
var telemetry_stride: int = 3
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
	elif profile in ["laboratory", "half-scale", "laboratory-batched"]:
		scale = 0.5
	if override_scale in SCALES:
		scale = override_scale
	var viewport: Viewport = get_viewport()
	# Camera and CanvasLayer stay in original coordinate space.
	viewport.scaling_3d_mode = original_mode if profile == "standard" and scale == original_scale else Viewport.SCALING_3D_MODE_BILINEAR
	viewport.scaling_3d_scale = scale
	key_light.shadow_enabled = original_shadow and profile not in ["fast", "laboratory", "shadows-off", "laboratory-batched"]
	rim_light.visible = original_rim and profile not in ["laboratory", "single-light", "laboratory-batched"]
	apply_artwork_profile()
	var after: Array = _projection()
	var max_origin_error: float = 0.0
	var max_direction_error: float = 0.0
	for index in range(9):
		max_origin_error = maxf(max_origin_error, before[1][index][0].distance_to(after[1][index][0]))
		max_direction_error = maxf(max_direction_error, before[1][index][1].distance_to(after[1][index][1]))
	projection_check = {"same_viewport": before[0] == after[0],
		"max_ray_origin_error_m": max_origin_error, "max_ray_direction_delta": max_direction_error}
	print("ASTROMECHA_RENDER_PROFILE ", JSON.stringify(snapshot()))

func apply_artwork_profile() -> void:
	if is_instance_valid(app.rig) and is_instance_valid(app.rig.artwork):
		app.rig.artwork.set_render_batching(profile == "laboratory-batched")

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
		"physics_hz": Engine.physics_ticks_per_second}
	if is_instance_valid(app.rig) and is_instance_valid(app.rig.artwork):
		result["batching"] = app.rig.artwork.render_batch_receipt()
	if measuring:
		result["draw_calls"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		result["primitives"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		result["objects"] = viewport.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_OBJECTS_IN_FRAME)
	return result

func _exit_tree() -> void:
	if measuring:
		RenderingServer.frame_pre_draw.disconnect(_pre_draw)
		RenderingServer.frame_post_draw.disconnect(_post_draw)
