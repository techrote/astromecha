extends Control
## Optional read-only HUD estimate of a detached fragment's projected drift.
## Sample once per rendered frame. The caller owns target selection and opt-in
## and calls reset() at context boundaries (focus, pause, mode/camera snap).
const HORIZON_SECONDS := 0.35
const FILTER_SECONDS := 0.07
const MIN_SAMPLES := 4
const MIN_SCREEN_SPEED := 12.0
const MIN_WORLD_SPEED := 0.015
const EDGE_MARGIN := 10.0
const MAX_FRAME_GAP := 0.125
const TINT := Color(0.64, 0.89, 0.97, 0.62)

var _fragment_id := 0
var _camera_id := 0
var _camera_pose := Transform3D.IDENTITY
var _bounds := Rect2()
var _sample_count := 0
var _screen := Vector2.ZERO
var _world := Vector3.ZERO
var _velocity := Vector2.ZERO
var _world_speed := 0.0
var _prediction := Vector2.ZERO
var _show_marker := false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	focus_mode = Control.FOCUS_NONE


func reset() -> void:
	_fragment_id = 0
	_camera_id = 0
	_sample_count = 0
	_velocity = Vector2.ZERO
	_world_speed = 0.0
	if _show_marker:
		_show_marker = false
		queue_redraw()


func sample(camera: Camera3D, fragment_id: int, world_point: Vector3, delta: float, enabled: bool) -> void:
	if not enabled or fragment_id == 0 or not is_instance_valid(camera) or not is_inside_tree() \
			or not camera.is_inside_tree() or camera.get_viewport() != get_viewport() \
			or not is_finite(delta) or delta <= 0.0 or delta > MAX_FRAME_GAP \
			or not world_point.is_finite() or camera.is_position_behind(world_point):
		reset()
		return
	var bounds := camera.get_viewport().get_visible_rect()
	var point := camera.unproject_position(world_point)
	if not point.is_finite() or not bounds.grow(-EDGE_MARGIN).has_point(point):
		reset()
		return
	var camera_id := camera.get_instance_id()
	var pose := camera.get_camera_transform()
	var camera_turn := pose.basis.get_rotation_quaternion().angle_to(_camera_pose.basis.get_rotation_quaternion())
	if fragment_id != _fragment_id or camera_id != _camera_id or bounds != _bounds \
			or camera_turn > deg_to_rad(12.0) or pose.origin.distance_to(_camera_pose.origin) > 4.0 \
			or point.distance_to(_screen) > bounds.size.length() * 0.11:
		reset()
		_fragment_id = fragment_id
		_camera_id = camera_id
		_bounds = bounds
		_sample_count = 1
	else:
		var weight := 1.0 - exp(-delta / FILTER_SECONDS)
		_velocity = _velocity.lerp((point - _screen) / delta, weight)
		_world_speed = lerpf(_world_speed, world_point.distance_to(_world) / delta, weight)
		_sample_count = mini(_sample_count + 1, MIN_SAMPLES)
	_screen = point
	_world = world_point
	_camera_pose = pose
	_prediction = _screen + _velocity * HORIZON_SECONDS
	var was_shown := _show_marker
	_show_marker = _sample_count >= MIN_SAMPLES and _velocity.length() >= MIN_SCREEN_SPEED \
			and _world_speed >= MIN_WORLD_SPEED and _prediction.is_finite() \
			and bounds.grow(-EDGE_MARGIN).has_point(_prediction)
	if _show_marker or was_shown:
		queue_redraw()


## Read-only viewport coordinate for debug/qualification; null when suppressed.
func projected_marker() -> Variant:
	return _prediction if _show_marker else null


func _draw() -> void:
	if not _show_marker:
		return
	# Convert the entire glyph, not just its center, so its geometry is in
	# viewport pixels even under a scaled or translated CanvasLayer.
	var to_local := get_global_transform_with_canvas().affine_inverse()
	var point := _prediction
	var diamond := PackedVector2Array([point + Vector2(0, -6), point + Vector2(6, 0),
			point + Vector2(0, 6), point + Vector2(-6, 0), point + Vector2(0, -6)])
	for i in range(diamond.size()):
		diamond[i] = to_local * diamond[i]
	draw_polyline(diamond, TINT, 1.0, true)
	var towards := (_screen - point).normalized()
	# Two subtle dashes immediately behind the diamond, not a persistent ray.
	var separation := point.distance_to(_screen)
	for start in [9.0, 16.0]:
		if separation > start + 4.0:
			draw_line(to_local * (point + towards * start),
					to_local * (point + towards * (start + 4.0)), Color(TINT, 0.38), 1.0, true)
