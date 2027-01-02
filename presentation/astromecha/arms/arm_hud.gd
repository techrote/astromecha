extends Control
## Read-only arm instruments; rendered markers always use physical world points.

const INK := Color(0.80, 0.88, 0.90)
const MUTED := Color(0.47, 0.62, 0.66)
const CYAN := Color(0.30, 0.87, 0.88)
const AMBER := Color(0.98, 0.68, 0.30)
const RED := Color(1.0, 0.32, 0.24)
const PANEL := Color(0.018, 0.042, 0.058, 0.93)

var state: Dictionary = {}
var camera: Camera3D
var _font: Font
var _scale: float = 1.0
var _panel: StyleBoxFlat

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font
	_panel = StyleBoxFlat.new()
	_panel.bg_color = PANEL
	_panel.set_border_width_all(1)
	_panel.set_corner_radius_all(2)

func refresh(value: Dictionary, view: Camera3D) -> void:
	state = value
	camera = view
	queue_redraw()

func _draw() -> void:
	if _font == null or state.is_empty():
		return
	_scale = clampf(minf(size.x / 1920.0, size.y / 1080.0), 0.66, 1.35)
	var s: float = _scale
	var selected: int = int(state.get("selected_index", 0))
	var rows: Array = state.get("arms", [])
	var row: Dictionary = {}
	for value: Dictionary in rows:
		if int(value.get("index", -1)) == selected:
			row = value
	var arm: Dictionary = row.get("arm", {})
	var grip: Dictionary = row.get("grip", {})
	var candidate: Dictionary = grip.get("candidate", {})
	var active: bool = bool(grip.get("active", false))
	var available: bool = bool(candidate.get("available", false))
	var mode: bool = bool(state.get("operation_mode", false))
	var load: float = float(grip.get("load_ratio", 0.0))
	var color: Color = RED if load >= 0.9 else (AMBER if load >= 0.65 else CYAN)
	var width: float = 500.0 * s
	var height: float = (174.0 if mode or active else 58.0) * s
	var rect := Rect2((size.x - width) * 0.5, size.y - 77.0 * s - height, width, height)
	_panel.border_color = Color(color if active else MUTED, 0.65)
	draw_style_box(_panel, rect)
	var x: float = rect.position.x + 16.0 * s
	var y: float = rect.position.y
	var phase: String = "GRIPPED" if active else ("CONTACT AVAILABLE" if available else str(arm.get("state", "STOWED")).to_upper())
	var title: String = "ARM %d  /  %s" % [selected + 1, phase] if int(state.get("count", 0)) > 0 else "PHYSICAL ARM LABORATORY"
	_text(Vector2(x, y + 25.0 * s), title, 14, color if active or available else INK)
	_text(Vector2(x + 340.0 * s, y + 25.0 * s), "U " + ("EXIT" if mode else "OPERATE"), 12, MUTED)
	if not mode and not active:
		_text(Vector2(x, y + 46.0 * s), "\\ CONTACT COURSE   ·   U ARM CONTROLS", 11, MUTED)
		return
	var reach: float = float(arm.get("reach_m", 0.0))
	var maximum: float = float(arm.get("max_reach_m", 0.0))
	_text(Vector2(x, y + 49.0 * s), "REACH %.2f / %.2f m" % [reach, maximum], 12, INK)
	_text(Vector2(x + 245.0 * s, y + 49.0 * s), "LOAD %3d%%" % roundi(load * 100.0), 12, color)
	var load_rect := Rect2(x + 330.0 * s, y + 39.0 * s, 134.0 * s, 10.0 * s)
	draw_rect(load_rect, Color(0.09, 0.16, 0.19))
	draw_rect(Rect2(load_rect.position, Vector2(load_rect.size.x * clampf(load, 0.0, 1.0), load_rect.size.y)), color)
	var note: String = str(state.get("last_reason", ""))
	if active:
		note = "BODY %s  ·  ERROR %.3f m" % [str(grip.get("body_id", "?")), float(grip.get("constraint_error_m", 0.0))]
		if load >= 0.8:
			note = "HIGH GRIP LOAD — reduce force or O release"
	elif available:
		note = "Pad in acquisition envelope · O to grip"
	if not active and float(candidate.get("relative_speed_m_s", 0.0)) > 0.25:
		note = "BRAKE: pad relative speed %.2f m/s; start at 0.2 m/s" % float(candidate.relative_speed_m_s)
	var rack: Dictionary = arm.get("contact_rack", {})
	if not active and str(rack.get("phase", "idle")) != "idle":
		note = "PUNCH %s  ·  RACK %.2f m" % [str(rack.phase).to_upper(), float(rack.rack_travel_m)]
	_text(Vector2(x, y + 74.0 * s), note, 11, color if active or available else AMBER)
	_text(Vector2(x, y + 103.0 * s), "I REACH / STOW   ·   O GRIP / RELEASE", 12, INK)
	_text(Vector2(x, y + 125.0 * s), "[ PULL / RETRACT   ·   ] PUSH / EXTEND", 12, INK)
	var select_hint: String = "N SELECT ARM   ·   " if int(state.get("count", 0)) > 1 else ""
	_text(Vector2(x, y + 151.0 * s), select_hint + ("; CONTACT PUNCH   ·   \\ RESET COURSE" if not rack.is_empty() else "START AT 0.2 m/s CONTACT   ·   \\ RESET COURSE"), 10, MUTED)
	_draw_world_markers(arm, grip, candidate, color, s)

func _draw_world_markers(arm: Dictionary, grip: Dictionary, candidate: Dictionary, color: Color, s: float) -> void:
	if not is_instance_valid(camera):
		return
	var pad: Variant = arm.get("pad_world_m")
	if pad is Vector3 and not camera.is_position_behind(pad):
		var point: Vector2 = camera.unproject_position(pad)
		draw_circle(point, 6.0 * s, color, false, 1.5, true)
		_text(point + Vector2(10.0, 5.0) * s, "PAD", 10, color)
	var anchor: Variant = grip.get("anchor_world_m") if bool(grip.get("active", false)) else candidate.get("position_world_m")
	if anchor is Vector3 and not camera.is_position_behind(anchor):
		var point: Vector2 = camera.unproject_position(anchor)
		draw_rect(Rect2(point - Vector2.ONE * 7.0 * s, Vector2.ONE * 14.0 * s), color, false, 1.5)
		var normal: Variant = grip.get("normal_world") if bool(grip.get("active", false)) else candidate.get("normal_world")
		if normal is Vector3 and not camera.is_position_behind(anchor + normal * 0.7):
			draw_line(point, camera.unproject_position(anchor + normal * 0.7), color, 2.0, true)

func _text(at: Vector2, value: String, point_size: int, color: Color) -> void:
	draw_string(_font, at, value, HORIZONTAL_ALIGNMENT_LEFT, -1, maxi(9, roundi(point_size * _scale)), color)

