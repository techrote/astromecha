extends Control
## Ordinary flight instruments stay separate from the optional engineering panel.

signal action_requested(action: String, value: Variant)

const INK := Color(0.76, 0.85, 0.88, 1.0)
const MUTED := Color(0.42, 0.57, 0.63, 1.0)
const CYAN := Color(0.39, 0.81, 0.86, 1.0)
const AMBER := Color(0.94, 0.64, 0.3, 1.0)
const PANEL := Color(0.025, 0.055, 0.075, 0.88)

var diagnostics_visible: bool = false
var help_visible: bool = false
var menu_open: bool = false
var state: Dictionary = {}
var settings_panel: PanelContainer
var _settings_widgets: Dictionary = {}
var _font: Font
var _notice: String = ""
var _notice_time: float = 0.0
var _scale: float = 1.0
var _menu_scroll: ScrollContainer

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font
	_build_menu()

func refresh(new_state: Dictionary) -> void:
	state = new_state
	queue_redraw()

func show_notice(message: String, duration_s: float = 3.5) -> void:
	_notice = message
	_notice_time = duration_s

func set_menu_open(open: bool) -> void:
	menu_open = open
	if is_instance_valid(settings_panel):
		settings_panel.visible = open
	mouse_filter = Control.MOUSE_FILTER_STOP if open else Control.MOUSE_FILTER_IGNORE
	if open:
		_sync_options()
	queue_redraw()

func _process(delta: float) -> void:
	_notice_time = maxf(0.0, _notice_time - delta)
	if is_instance_valid(settings_panel):
		var width: float = minf(830.0, size.x - 40.0)
		var height: float = minf(900.0, size.y - 48.0)
		settings_panel.position = Vector2((size.x - width) * 0.5, (size.y - height) * 0.5)
		settings_panel.size = Vector2(width, height)
	queue_redraw()

func _draw() -> void:
	if _font == null or state.is_empty():
		return
	_scale = clampf(minf(size.x / 1920.0, size.y / 1080.0), 0.66, 1.35)
	var s: float = _scale
	var pad: float = 36.0 * s
	var tele: Dictionary = state.get("telemetry", {})
	var tool: Dictionary = state.get("tool", {})
	var mode: String = str(tele.get("mode", state.get("mode", "assisted"))).to_upper()
	var profile: String = str(tele.get("profile_id", tele.get("profile", "industrial"))).to_upper()
	var speed: float = float(state.get("speed_m_s", 0.0))
	_panel(Rect2(pad, pad, 357.0 * s, 78.0 * s))
	_text(Vector2(pad + 18.0 * s, pad + 30.0 * s), "A S T R O M E C H A", 22, INK)
	_text(Vector2(pad + 18.0 * s, pad + 57.0 * s), "RIG 01  /  " + profile + "  /  CUMULATIVE 001", 12, MUTED)
	var mode_width: float = 270.0 * s
	_panel(Rect2(size.x * 0.5 - mode_width * 0.5, pad, mode_width, 55.0 * s))
	_text_center(Vector2(size.x * 0.5, pad + 24.0 * s), mode, 18, CYAN if mode != "MANUAL" else AMBER)
	_text_center(Vector2(size.x * 0.5, pad + 43.0 * s), "TAB MODE  /  " + ("M" if OS.has_feature("web") else "ESC") + " FLIGHT CONSOLE", 10, MUTED)
	var align: Dictionary = state.get("alignment", {})
	var align_text: String = "ALIGN ON / " + str(align.get("status", "ACQUIRING")) if bool(align.get("active", false)) else "ALIGN OFF"
	if bool(align.get("manual_interrupted", false)):
		align_text = str(align.get("status", "INTERRUPTED"))
	var align_hint: String = "GRIP / MANUAL A G · C V" if _gripped_esdf() else align_text + ("  /  Q " if _esdf_hud() else "  /  F ") + str(align.get("activation_policy", "hold")).to_upper()
	_text_center(Vector2(size.x * 0.5, pad + 75.0 * s), align_hint, 11, CYAN if str(align.get("status", "")) == "ALIGNED" else AMBER)
	_text_center(Vector2(size.x * 0.5, pad + 94.0 * s), str(state.get("camera_label", "FREE VIEW")) + ("  /  T TOGGLE" if _esdf_hud() else "  /  R TOGGLE"), 11, CYAN)
	_draw_target(pad, s)
	_draw_flight_instruments(pad, s, tele, speed)
	_draw_tool(pad, s, tool)
	if not help_visible and not menu_open and state.has("flight_vector_readout"):
		_draw_flight_vectors(pad, s, state.flight_vector_readout)
	_draw_reticles(s, tool)
	_draw_velocity(s, speed)
	_draw_landmarks(s)
	if diagnostics_visible:
		_draw_diagnostics(pad, s, tele)
	if help_visible:
		_draw_help(pad, s)
	else:
		_text_center(Vector2(size.x * 0.5, size.y - 35.0 * s), ("SHIFT ENGINE · E/D THROTTLE · X RETROGRADE · U ARMS · I REACH · O GRIP · " if _esdf_hud() else "W / SHIFT MAIN   ·   B BRAKE   ·   F ALIGN HULL   ·   LMB FIRE   ·   G TOOL   ·   T TARGET   ·   ") + ("H" if OS.has_feature("web") else "F1") + " CONTROLS", 13, MUTED)
	if bool(state.get("capturing", false)):
		_text(Vector2(pad + 4.0 * s, pad + 100.0 * s), "● PERFORMANCE CAPTURE  /  " + ("P" if OS.has_feature("web") else "F9") + " STOP", 13, AMBER)
	if _notice_time > 0.0:
		var box := Rect2(size.x * 0.5 - 340.0 * s, size.y * 0.16, 680.0 * s, 43.0 * s)
		_panel(box)
		_text_center(Vector2(size.x * 0.5, box.position.y + 28.0 * s), _notice, 14, AMBER)
	if menu_open:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.0, 0.015, 0.025, 0.58))

func _draw_flight_instruments(pad: float, s: float, tele: Dictionary, speed: float) -> void:
	var y: float = size.y - 232.0 * s
	var width: float = 362.0 * s
	_panel(Rect2(pad, y, width, 164.0 * s))
	_text(Vector2(pad + 18.0 * s, y + 24.0 * s), "VELOCITY", 11, MUTED)
	_text(Vector2(pad + 18.0 * s, y + 67.0 * s), "%05.1f" % speed, 38, INK)
	_text(Vector2(pad + 172.0 * s, y + 65.0 * s), "m/s", 17, MUTED)
	if _esdf_hud():
		_draw_esdf_engine(pad, y, s)
		return
	var throttle: float = float(state.get("main_throttle", 0.0))
	var output: float = float(state.get("main_output", throttle))
	_text(Vector2(pad + 18.0 * s, y + 96.0 * s), "MAIN  %3d%%" % roundi(throttle * 100.0), 13, AMBER if throttle > 0.0 else MUTED)
	_bar(Rect2(pad + 128.0 * s, y + 84.0 * s, 215.0 * s, 12.0 * s), output, AMBER)
	var stopping: float = float(tele.get("stopping_distance_m", tele.get("braking_distance_m", 0.0)))
	var stop_text: String = "BRAKE  ~%.0f m" % stopping if stopping < 99999.0 else "BRAKE  REORIENT"
	_text(Vector2(pad + 18.0 * s, y + 123.0 * s), stop_text, 13, AMBER if stopping > 120.0 else INK)
	_text(Vector2(pad + 18.0 * s, y + 145.0 * s), "CURRENT ATTITUDE ESTIMATE · SPOOL ADDS DISTANCE", 9, MUTED)
	if bool(state.get("braking", false)):
		_text(Vector2(pad + 210.0 * s, y + 122.0 * s), "COUNTERTHRUST", 10, CYAN)

func _draw_flight_vectors(pad: float, s: float, sample: Dictionary) -> void:
	var width: float = 374.0 * s
	var x: float = size.x - pad - width
	var y: float = size.y - 354.0 * s
	_panel(Rect2(x, y, width, 113.0 * s))
	var left: float = x + 16.0 * s
	_text(Vector2(left, y + 20.0 * s), "FLIGHT VECTORS · WORLD XYZ", 12, CYAN)
	var rows: Array[String] = [
		"POS m     " + _vector_components(sample.position_m, 1),
		"VEL m/s   " + _vector_components(sample.velocity_m_s, 2),
		"NOSE      " + _vector_components(sample.forward, 3),
		"HULL UP   " + _vector_components(sample.up, 3),
	]
	for index in range(rows.size()):
		_text(Vector2(left, y + (41.0 + index * 19.0) * s), rows[index], 12, INK)

func _vector_components(vector: Vector3, digits: int) -> String:
	return "[%+.*f, %+.*f, %+.*f]" % [digits, vector.x, digits, vector.y, digits, vector.z]

func _draw_tool(pad: float, s: float, tool: Dictionary) -> void:
	var width: float = 374.0 * s
	var x: float = size.x - pad - width
	var y: float = size.y - 232.0 * s
	_panel(Rect2(x, y, width, 164.0 * s))
	_text(Vector2(x + 18.0 * s, y + 26.0 * s), str(tool.get("label", "IMPACT DRIVER")), 18, INK)
	var readiness: float = float(tool.get("ready_fraction", 1.0))
	_bar(Rect2(x + 18.0 * s, y + 44.0 * s, width - 36.0 * s, 6.0 * s), readiness, AMBER)
	var status: String = "READY"
	if bool(state.get("retained_target_off_view", false)):
		status = "TARGET OFF VIEW / FIRE INHIBITED"
	elif bool(tool.get("aim_limited", false)):
		status = _tool_arc_hint()
	elif float(tool.get("cooldown_s", 0.0)) > 0.0:
		status = "RECHARGING  %.1f s" % float(tool.get("cooldown_s", 0.0))
	elif not bool(tool.get("ready", true)):
		status = "FIRING INHIBITED"
	_text(Vector2(x + 18.0 * s, y + 76.0 * s), status, 13, AMBER)
	_text(Vector2(x + 18.0 * s, y + 108.0 * s), "%d CHUNKS DETACHED" % int(tool.get("detached_count", 0)), 14, INK)
	_text(Vector2(x + 18.0 * s, y + 132.0 * s), "%.1f t EXCAVATED" % (float(tool.get("detached_mass_kg", 0.0)) / 1000.0), 12, MUTED)
	_text(Vector2(x + 230.0 * s, y + 145.0 * s), "TOOL IN CONSOLE" if _esdf_hud() else "G SWITCH TOOL", 10, MUTED)

func _draw_target(pad: float, s: float) -> void:
	var width: float = 365.0 * s
	var x: float = size.x - pad - width
	_panel(Rect2(x, pad, width, 95.0 * s))
	var target_name: String = str(state.get("target_name", "NO REFERENCE TARGET"))
	_text(Vector2(x + 18.0 * s, pad + 26.0 * s), target_name.to_upper(), 15, INK)
	if bool(state.get("has_target", false)):
		var distance: float = float(state.get("target_distance_m", 0.0))
		var closing: float = float(state.get("closing_speed_m_s", 0.0))
		_text(Vector2(x + 18.0 * s, pad + 53.0 * s), "%0.0f m" % distance, 20, CYAN)
		_text(Vector2(x + 158.0 * s, pad + 53.0 * s), "%+.1f m/s CLOSING" % closing, 13, AMBER if closing > 10.0 else INK)
		_text(Vector2(x + 18.0 * s, pad + 77.0 * s), str(state.get("target_range_label", "OBJECT CENTRE")) + ("  ·  REFERENCE IN CONSOLE" if _esdf_hud() else "  ·  T SELECT  /  Y RELATIVE"), 10, MUTED)
	else:
		_text(Vector2(x + 18.0 * s, pad + 54.0 * s), "SELECT REFERENCE IN FLIGHT CONSOLE" if _esdf_hud() else "T SELECTS THE OBJECT UNDER YOUR AIM", 11, MUTED)
		_text(Vector2(x + 18.0 * s, pad + 77.0 * s), "POINTING AND TRAVEL ARE DIFFERENT", 10, CYAN)
	if bool(state.get("reference_assist", false)):
		_text(Vector2(x + 11.0 * s, pad + 115.0 * s), "TARGET-RELATIVE DAMPING", 12, CYAN)

func _draw_reticles(s: float, tool: Dictionary) -> void:
	var aim: Vector2 = state.get("aim_screen", size * 0.5)
	var color: Color = AMBER if bool(tool.get("aim_limited", false)) else (CYAN if bool(tool.get("ready", true)) else MUTED)
	var radius: float = 21.0 * s
	draw_arc(aim, radius, 0, TAU, 48, Color(color, 0.5), 1.0, true)
	for direction in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		draw_line(aim + direction * (radius - 5.0 * s), aim + direction * (radius + 7.0 * s), color, 1.0, true)
	draw_circle(aim, 1.5 * s, color)
	var center: Vector2 = size * 0.5
	if state.has("heading_screen"):
		var heading: Vector2 = state.heading_screen
		if Rect2(Vector2(20, 145), size - Vector2(40, 295)).has_point(heading):
			draw_circle(heading, 4.0 * s, MUTED, false, 1.0, true)
			_text(heading + Vector2(10.0, -8.0) * s, "HULL", 10, MUTED)
		else:
			_text_center(Vector2(center.x, 154.0 * s), _off_view_hint(), 11, MUTED)
	elif bool(state.get("hull_off_view", false)):
		_text_center(Vector2(center.x, 154.0 * s), _off_view_hint(), 11, MUTED)
	if bool(state.get("retained_target_off_view", false)):
		_text_center(Vector2(center.x, center.y + 98.0 * s), "WORLD TARGET OFF VIEW / FIRING INHIBITED / MOVE MOUSE TO RETARGET", 11, AMBER)
	elif bool(state.get("alignment", {}).get("target_retained", false)):
		_text(aim + Vector2(26.0, -25.0) * s, "WORLD AIM", 10, CYAN)
	if bool(tool.get("aim_limited", false)):
		_text_center(aim + Vector2(0, 38.0 * s), _tool_arc_hint(), 11, AMBER)
	if bool(state.get("tool_point_visible", false)):
		var actual: Vector2 = state.get("tool_screen", aim)
		var d: float = 7.0 * s
		var points := PackedVector2Array([actual + Vector2(0, -d), actual + Vector2(d, 0), actual + Vector2(0, d), actual + Vector2(-d, 0), actual + Vector2(0, -d)])
		draw_polyline(points, CYAN if not bool(tool.get("aim_limited", false)) else AMBER, 1.0, true)
	if bool(state.get("freelook", false)):
		_text_center(Vector2(center.x, center.y + 70.0 * s), "CAMERA ORBIT  /  RELEASE TO KEEP VIEW", 11, MUTED)
	elif bool(state.get("recovery_camera", false)):
		_text_center(Vector2(center.x, center.y + 70.0 * s), "HULL TUMBLE / ACRO RATE DAMPING" if _esdf_hud() else "HULL TUMBLE  /  HOLD B TO RECOVER", 12, AMBER)

func _draw_velocity(s: float, speed: float) -> void:
	if speed < 0.15:
		return
	var pos: Vector2 = state.get("velocity_screen", size * 0.5)
	var onscreen: bool = bool(state.get("velocity_visible", false))
	if onscreen:
		draw_arc(pos, 10.0 * s, 0.0, TAU, 32, CYAN, 1.0, true)
		draw_line(pos + Vector2(-19.0, 0.0) * s, pos + Vector2(-10.0, 0.0) * s, CYAN, 1.0, true)
		draw_line(pos + Vector2(10.0, 0.0) * s, pos + Vector2(19.0, 0.0) * s, CYAN, 1.0, true)
		draw_line(pos + Vector2(0.0, -18.0) * s, pos + Vector2(0.0, -10.0) * s, CYAN, 1.0, true)
		_text(pos + Vector2(17.0, 21.0) * s, "TRAVEL", 9, CYAN)
	else:
		var direction: Vector2 = state.get("velocity_edge_direction", Vector2.DOWN)
		var center: Vector2 = size * 0.5
		var edge: Vector2 = center + direction * minf(size.x, size.y) * 0.36
		var side: Vector2 = Vector2(-direction.y, direction.x)
		draw_polyline(PackedVector2Array([edge - direction * 12.0 * s + side * 6.0 * s, edge, edge - direction * 12.0 * s - side * 6.0 * s]), CYAN, 1.5, true)
		_text(edge + Vector2(10.0, 18.0) * s, "TRAVEL OFF VIEW", 9, CYAN)

func _draw_landmarks(s: float) -> void:
	for point in state.get("landmark_screens", []):
		var p: Vector2 = point.screen
		if p.x < 20.0 or p.y < 145.0 * s or p.x > size.x - 20.0 or p.y > size.y - 260.0 * s:
			continue
		var selected: bool = bool(point.get("selected", false))
		var color: Color = CYAN if selected else Color(MUTED, 0.55)
		var extent: float = 8.0 * s
		draw_line(p + Vector2(-extent, -extent), p + Vector2(-extent, -extent * 0.3), color, 1.0, true)
		draw_line(p + Vector2(-extent, -extent), p + Vector2(-extent * 0.3, -extent), color, 1.0, true)
		draw_line(p + Vector2(extent, extent), p + Vector2(extent, extent * 0.3), color, 1.0, true)
		draw_line(p + Vector2(extent, extent), p + Vector2(extent * 0.3, extent), color, 1.0, true)
		if selected or float(point.get("distance", 0.0)) > 220.0:
			_text(p + Vector2(15.0, -12.0) * s, str(point.name).to_upper(), 10, color)
			_text(p + Vector2(15.0, 4.0) * s, "%.0f m" % float(point.distance), 9, color)

func _draw_diagnostics(pad: float, s: float, tele: Dictionary) -> void:
	var rect := Rect2(pad, pad + 128.0 * s, 480.0 * s, 382.0 * s)
	_panel(rect)
	var rows: Array[String] = ["ENGINEERING / " + ("J" if OS.has_feature("web") else "F3"), "Rapier 3D  |  fixed %.0f Hz" % float(Engine.physics_ticks_per_second)]
	var velocity: Vector3 = tele.get("linear_velocity", tele.get("linear_velocity_m_s", Vector3.ZERO))
	var omega: Vector3 = tele.get("angular_velocity", tele.get("angular_velocity_rad_s", Vector3.ZERO))
	rows.append("v  [%+.2f %+.2f %+.2f] m/s" % [velocity.x, velocity.y, velocity.z])
	rows.append("ω  [%+.3f %+.3f %+.3f] rad/s" % [omega.x, omega.y, omega.z])
	rows.append("Mass  %.0f kg" % float(tele.get("mass_kg", 0.0)))
	rows.append("Force requested   " + _vector(tele.get("requested_force_n", Vector3.ZERO)))
	rows.append("Force delivered   " + _vector(tele.get("delivered_force_n", Vector3.ZERO)))
	rows.append("Torque requested  " + _vector(tele.get("requested_torque_nm", Vector3.ZERO)))
	rows.append("Torque delivered  " + _vector(tele.get("delivered_torque_nm", Vector3.ZERO)))
	var rcs_demand: float = 0.0
	var rcs_output: float = 0.0
	var rcs_count: int = 0
	var active_jets: int = 0
	for nozzle in tele.get("thrusters", []):
		if str(nozzle.get("group", "")) == "main":
			continue
		rcs_count += 1
		rcs_demand += float(nozzle.get("demand", 0.0))
		rcs_output += float(nozzle.get("output", 0.0))
		if float(nozzle.get("output", 0.0)) > 0.01:
			active_jets += 1
	rows.append("RCS %.0f%% demand / %.0f%% output  (%d active)" % [100.0 * rcs_demand / maxi(rcs_count, 1), 100.0 * rcs_output / maxi(rcs_count, 1), active_jets])
	var world: Dictionary = state.get("world", {})
	rows.append("Asteroids %d  |  fragments %d / %d" % [int(world.get("asteroid_count", world.get("asteroids", 0))), int(world.get("fragment_count", world.get("fragments", 0))), int(world.get("fragment_limit", 128))])
	rows.append("Awake %d  |  rigid %d  |  shapes %d" % [int(world.get("active_bodies", 0)), int(world.get("rigid_bodies", 0)), int(world.get("collision_shapes", 0))])
	rows.append("Frame %.2f ms  |  physics %.2f ms" % [float(state.get("frame_ms", 0.0)), float(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0])
	rows.append("Strike %.2f ms  |  worst %.2f ms" % [float(world.get("last_destruction_ms", 0.0)), float(world.get("maximum_destruction_ms", 0.0))])
	rows.append(("P" if OS.has_feature("web") else "F9") + " records a sustained performance capture")

	for index in range(rows.size()):
		_text(rect.position + Vector2(14.0 * s, (23.0 + index * 22.0) * s), rows[index], 12, CYAN if index == 0 else INK)

func _draw_help(pad: float, s: float) -> void:
	var width: float = 490.0 * s
	var rect := Rect2(size.x - pad - width, pad + 150.0 * s, width, 606.0 * s)
	_panel(rect)
	var rows: Array[String] = [
		"FLIGHT REFERENCE / " + ("H" if OS.has_feature("web") else "F1"), "W / Shift  —  hold main engines", "Mouse wheel  —  zoom (optional throttle)", "X  —  cut main throttle immediately", "Z / S  —  fine forward / reverse", "A / D  —  lateral translation", "Space / " + ("V" if OS.has_feature("web") else "Ctrl") + "  —  vertical translation", "Mouse  —  aim only; C centres reticle", "Arrows  —  pitch / yaw; Q / E roll", "B  —  finite braking; turn early", "Tab or 1 / 2 / 3  —  flight mode", "RMB  —  orbit camera; view stays", "F  —  align hull (hold or chosen toggle)", "R  —  toggle full hull camera lock", "RMB + Q / E  —  camera-only roll", "LMB  —  fire; G switches tool", "T  —  select reference; Y relative assist", ("M console  —  translation / rotation damping" if OS.has_feature("web") else "F4 / F5  —  translation / rotation damping"), ("M" if OS.has_feature("web") else "Esc") + "  —  pause and tune / restart", ("J  —  diagnostics; P capture" if OS.has_feature("web") else "F3  —  diagnostics; F9 capture"), "", "CONTROLLER", "Left stick translate; right stick rotate", "RT main / LT brake; bumpers up / down", "A fire; B tool; X target; Y flight mode", "D-pad left / right roll; Start console"
	]
	if _esdf_hud():
		rows = ["ESDF FLIGHT REFERENCE / " + ("H" if OS.has_feature("web") else "F1"), "Shift — toggle main engine", "E / D — tap 2.5%; hold >0.20s: 35%/s",
			"X — hold to align retrograde; Shift to burn", "No reverse engine or universal brake",
			"S / F — lateral thrust; Space / Z — vertical", "Ctrl descent native; optional in browser (avoid shortcuts)",
			"A / G — yaw; W / R — roll; C / V — pitch", "Q — explicit hull alignment, hold or toggle",
			"Mouse — independent aim; LMB — fire", "RMB — spherical orbit; RMB + W/R — camera roll",
			"T — full attitude camera lock", "Wheel — camera rest distance",
			"Tab — flight mode (Acro, Manual, Assisted, Precision)",
			"Acro arrests spin but coasts in translation", "M / Esc — flight console; cuts main engine",
			"Console — references, tool, assistance, rendering",
			"J — diagnostics; P — capture; Backspace — centre aim",
			"U — arm mode; I — reach / stow",
			"O — grip / release; [ / ] — pull / push",
			"N — select arm; Backslash — reset arm course",
			"Console — arm courses and historical flight preset",
			"Grips use finite force; cut propulsion before contact"]
	rows.append("TETHER   , attach/release   . reel   / pay out")
	for index in range(rows.size()):
		_text(rect.position + Vector2(18.0 * s, (28.0 + index * 22.0) * s), rows[index], 12 if index > 0 else 16, CYAN if index == 0 or rows[index] == "CONTROLLER" else INK)

func _build_menu() -> void:
	settings_panel = PanelContainer.new()
	settings_panel.name = "AccessibleFlightConsole"
	settings_panel.visible = false
	settings_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	settings_panel.add_theme_stylebox_override("panel", _style(Color("0c1c27"), Color("365564"), 24))
	add_child(settings_panel)
	_menu_scroll = ScrollContainer.new()
	_menu_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_menu_scroll.follow_focus = true
	settings_panel.add_child(_menu_scroll)
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 11)
	_menu_scroll.add_child(column)
	_label(column, "FLIGHT CONSOLE", 26, CYAN)
	_label(column, "Simulation paused. Settings are saved on this machine.", 14, MUTED)
	_button(column, "RESUME FLIGHT  ·  " + ("M" if OS.has_feature("web") else "ESC"), "resume", true)
	_button(column, "OPEN MOUSE FLIGHT PANEL  ·  ESDF", "mouse_flight_panel", true)
	_heading(column, "CONTROL AND ASSISTANCE")
	_option(column, "Control preset", "control_preset", ["ESDF propulsion management", "Historical integrated controls"], ["esdf", "legacy"])
	_option(column, "Flight mode", "mode", ["Manual inertial", "Assisted manoeuvring", "Precision operation", "Acro rate / inertial translation"], ["manual", "assisted", "precision", "acro"])
	_option(column, "Trim reference", "translation_frame", ["Spacecraft axes", "Camera axes"], ["hull", "camera"])
	_option(column, "Attitude reference (ESDF)", "rotation_frame", ["Spacecraft axes", "Camera axes"], ["hull", "camera"])
	_toggle(column, "Tap to latch held flight / tether inputs (keyboard)", "keyboard_toggle_hold")
	_toggle(column, "Allow Ctrl descent on Web (Z is browser-safe)", "ctrl_descent")
	_toggle(column, "Experimental side / vertical boosts (ESDF)", "side_boost_enabled")
	_label(column, "Hold S/F/Space/Z and tap B, or use Boost arrows in the mouse flight panel.", 13, MUTED)
	_label(column, "Mouse aims independently. ESDF: Q aligns, X requests retrograde; legacy: F aligns.", 13, MUTED)
	_option(column, "Explicit alignment activation", "alignment_activation", ["Hold Q / F (default)", "Press Q / F to toggle"], ["hold", "toggle"])
	_label(column, "Manual attitude or orbit cancels target alignment. Release and press Q / F again.", 13, MUTED)
	_heading(column, "EXPERIMENTAL SPACE CAMERA")
	_button(column, "TOGGLE FULL HULL ATTITUDE LOCK  ·  T / LEGACY R", "camera_lock", true)
	_label(column, "RMB orbits without poles; ESDF RMB + W/R rolls the view (legacy Q/E).", 13, MUTED)
	_option(column, "Camera following", "camera_follow", ["Rigid reference", "Radial elastic tether", "Three-dimensional elastic centre", "Cinematic soft follow"], ["rigid", "radial", "elastic_3d", "cinematic"])
	_toggle(column, "World vector / orientation readout", "flight_vector_readout")
	_label(column, "Cinematic follows the nose and leads forward motion without copying hull roll. RMB temporarily takes over. While unlocked, it uses a fixed soft spring; rest distance and lag limit still apply.", 13, MUTED)
	_slider(column, "Tether rest distance (m)", "camera_distance", 13.0, 45.0, 1.0)
	_slider(column, "Spring response (rad/s)", "camera_omega", 1.0, 10.0, 0.5)
	_slider(column, "Damping ratio", "camera_damping", 0.5, 2.0, 0.1)
	_slider(column, "Maximum displacement (m)", "camera_max_displacement", 0.0, 8.0, 0.5)
	_label(column, "Locked view uses axial elasticity to preserve straight-astern geometry. Explicit alignment with hull lock retains a world-space aim point; mouse motion retargets it.", 13, MUTED)
	_heading(column, "INPUT AND ASSISTANCE TUNING")
	_toggle(column, "Responsive finite turning authority", "responsive_rotation")
	_toggle(column, "Legacy only: wheel latches main throttle", "wheel_throttle")
	_toggle(column, "Invert aim cursor Y", "invert_y")
	_toggle(column, "Invert controller pitch", "controller_invert_y")
	_toggle(column, "Translation damping in assisted modes", "translation_assist")
	_toggle(column, "Rotation damping in assisted modes", "rotation_assist")
	_slider(column, "Mouse sensitivity", "mouse_sensitivity", 0.2, 2.5, 0.05)
	_slider(column, "Controller deadzone", "controller_deadzone", 0.05, 0.35, 0.01)
	_slider(column, "Controller response curve", "controller_curve", 1.0, 2.5, 0.1)
	_slider(column, "Assistance strength", "assist_strength", 0.15, 1.5, 0.05)
	_slider(column, "Precision authority", "precision_scale", 0.05, 0.5, 0.01)
	_heading(column, "RENDERING (PRESENTATION ONLY)")
	_option(column, "Rendering profile", "render_profile", ["Standard", "Fast", "Laboratory", "Laboratory-batched"], ["standard", "fast", "laboratory", "laboratory-batched"])
	_option(column, "World resolution scale", "render_scale", ["100%", "75%", "50%", "37.5%", "25%"], [1.0, 0.75, 0.5, 0.375, 0.25])
	_label(column, "K cycles Standard / Fast / Laboratory; L cycles resolution. Batched is selectable here. Simulation and camera state are not reset.", 13, MUTED)
	_heading(column, "VIEW AND SOUND")
	_toggle(column, "Moving world starfield (off: stable dark background)", "starfield")
	_slider(column, "Camera orbit sensitivity", "orbit_sensitivity", 0.3, 2.5, 0.05)
	_slider(column, "Machinery audio", "audio_level", 0.0, 1.0, 0.05)
	_toggle(column, "Landmark markers", "landmark_markers")
	_heading(column, "PHYSICAL HANDLING CONFIGURATIONS")
	_label(column, "Changing configuration respawns the craft at the start. Excavation remains.", 13, MUTED)
	_button(column, "RETURN CRAFT TO START  ·  KEEP FIELD CHANGES", "recover_craft", true)
	_button(column, "HEAVY INDUSTRIAL  ·  deliberate, 14 tonne machinery", "profile", "industrial")
	_button(column, "BALANCED ORBITAL  ·  intermediate mass and authority", "profile", "balanced")
	_button(column, "SURVEY RIG  ·  lighter and more agile", "profile", "survey")
	_heading(column, "TOOL AND OPERATING REFERENCE")
	_button(column, "CYCLE MOUNTED TOOL", "tool_mode", true)
	_button(column, "SELECT TARGET UNDER AIM", "select_target", true)
	_button(column, "TOGGLE TARGET-RELATIVE DAMPING", "reference", true)
	_button(column, "CENTRE AIM CURSOR", "center_aim", true)
	_heading(column, "FIELD AND EVIDENCE")
	_label(column, "Field restart regenerates the seed and clears excavation and debris.", 13, MUTED)
	var fields := HBoxContainer.new()
	fields.add_theme_constant_override("separation", 10)
	column.add_child(fields)
	for density in ["sparse", "standard", "dense"]:
		_button(fields, density.to_upper() + " FIELD", "density", density)
	_heading(column, "EXPERIMENTAL PHYSICAL ARM LABORATORY")
	_label(column, "Each course explicitly resets the physical initial condition. ESDF approach: Shift main engine, X retrograde alignment, Shift braking burn; arrive slowly. U arms · I reach · O grip · [ pull · ] push.", 13, MUTED)
	for course: String in ["field", "field_comparison", "landing", "transit", "moving", "fragment"]:
		var label: String = {"field": "ORDINARY FIELD  ·  articulated arm", "field_comparison": "ORDINARY FIELD  ·  arm-free comparison", "landing": "COMPLIANT CONTACT  ·  massive asteroid", "transit": "POWERED APPROACH  ·  main burn, brake and contact", "moving": "DYNAMIC ANCHOR  ·  moving / rotating asteroid", "fragment": "FRAGMENT HANDLING  ·  freely moving small body"}[course]
		var button: Button = _button(column, label, "arm_laboratory", course)
		button.set_meta("observation_action", "arm_laboratory")
		button.set_meta("observation_value", course)
		_settings_widgets["arm_lab_" + course] = button
	_label(column, "Backslash repeats the selected arm course. O releases a held grip even with arm controls idle. Mouse aiming, LMB tool, RMB view, and flight controls remain available.", 13, MUTED)
	_button(column, "START / STOP PERFORMANCE CAPTURE  ·  F9", "capture", true)
	_button(column, "DOWNLOAD CAPTURES: BROWSER TOOLBAR" if OS.has_feature("web") else "OPEN CAPTURES FOLDER", "open_captures", true)
	_button(column, "SHOW / HIDE ENGINEERING DIAGNOSTICS  ·  F3", "diagnostics", true)
	_button(column, "RESTORE CONTROL DEFAULTS", "defaults", true)
	_label(column, "Manual release preserves momentum. Assistance and braking use finite physical thrusters.", 13, MUTED)
	_label(column, "ESDF: Shift engages / disengages. E/D tap steps 2.5 percentage points; hold past 0.20s to adjust at 35 points/s, in standby or engaged. X aligns retrograde; no automatic burn.", 13, MUTED)
	_label(column, "Only the legacy layout has momentary W/Shift and universal B braking. ESDF cuts on pause/focus loss and requires deliberate re-engagement.", 13, MUTED)
	_button(column, "RESUME FLIGHT", "resume", true)
	_button(column, "QUIT TO DESKTOP", "quit", true)

func get_settings_observation() -> Dictionary:
	# Read-only UI geometry for the ordinary-input laboratory. There are no
	# mutation callbacks, hidden keyboard shortcuts, or configuration setters.
	if not menu_open:
		return {}
	var result: Dictionary = {}
	var clip: Rect2 = _menu_scroll.get_global_rect()
	var scrollbar: VScrollBar = _menu_scroll.get_v_scroll_bar()
	var scrollbar_rect: Rect2 = scrollbar.get_global_rect()
	for key in _settings_widgets:
		var control: Control = _settings_widgets[key]
		var rect: Rect2 = control.get_global_rect()
		var row: Dictionary = {"rect": [rect.position.x, rect.position.y, rect.size.x, rect.size.y],
			"clip_rect": [clip.position.x, clip.position.y, clip.size.x, clip.size.y],
			"scrollbar_rect": [scrollbar_rect.position.x, scrollbar_rect.position.y, scrollbar_rect.size.x, scrollbar_rect.size.y],
			"scrollbar_value": scrollbar.value, "scrollbar_min": scrollbar.min_value,
			"scrollbar_max": scrollbar.max_value, "scrollbar_page": scrollbar.page,
			"scrollbar_visible": scrollbar.is_visible_in_tree()}
		if control is OptionButton:
			row.type = "option"
			row.value = control.get_item_metadata(control.selected)
			row.options = []
			for index in range(control.item_count):
				row.options.append({"value": control.get_item_metadata(index), "label": control.get_item_text(index)})
		elif control is Range:
			row.type = "range"
			row.value = control.value
			row.min = control.min_value
			row.max = control.max_value
			row.step = control.step
		elif control is BaseButton and control.has_meta("observation_action"):
			row.type = "action"
			row.action = str(control.get_meta("observation_action"))
			row.value = control.get_meta("observation_value")
		elif control is BaseButton:
			row.type = "toggle" if control.toggle_mode else "action"
			row.value = control.button_pressed
		result[key] = row
	return result

func _sync_options() -> void:
	var options: Dictionary = state.get("settings", {})
	for key in _settings_widgets:
		var node: Control = _settings_widgets[key]
		var value: Variant = options.get(key, null)
		if key == "mode":
			value = state.get("mode", "assisted")
		if value == null:
			continue
		if node is Range:
			node.set_value_no_signal(float(value))
			if node.has_meta("readout"):
				(node.get_meta("readout") as Label).text = "%.2f" % float(value)
		elif node is OptionButton:
			for index in range(node.item_count):
				if node.get_item_metadata(index) == value:
					node.select(index)
		elif node is BaseButton:
			node.set_pressed_no_signal(bool(value))

func _heading(parent: Control, text: String) -> void:
	var spacer := Control.new()
	spacer.custom_minimum_size.y = 10
	parent.add_child(spacer)
	_label(parent, text, 16, CYAN)

func _label(parent: Control, text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", font_size)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(label)
	return label

func _button(parent: Control, text: String, action: String, value: Variant) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size.y = 40
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.add_theme_font_size_override("font_size", 14)
	button.add_theme_stylebox_override("normal", _style(Color("122b3b"), Color("315367"), 10))
	button.add_theme_stylebox_override("hover", _style(Color("1e4051"), CYAN, 10))
	button.add_theme_stylebox_override("pressed", _style(Color("204c58"), AMBER, 10))
	button.pressed.connect(func(): action_requested.emit(action, value))
	parent.add_child(button)
	if action == "select_target":
		_settings_widgets[action] = button
	return button

func _toggle(parent: Control, text: String, key: String) -> void:
	var check := CheckButton.new()
	check.text = text
	check.add_theme_font_size_override("font_size", 14)
	check.custom_minimum_size.y = 36
	check.toggled.connect(func(value: bool): action_requested.emit(key, value))
	parent.add_child(check)
	_settings_widgets[key] = check

func _slider(parent: Control, text: String, key: String, minimum: float, maximum: float, step: float) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	parent.add_child(row)
	var label: Label = _label(row, text, 14, INK)
	label.custom_minimum_size.x = 245
	label.size_flags_horizontal = Control.SIZE_FILL
	var slider := HSlider.new()
	slider.min_value = minimum
	slider.max_value = maximum
	slider.step = step
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.custom_minimum_size = Vector2(150, 32)
	row.add_child(slider)
	var readout: Label = _label(row, "", 13, CYAN)
	readout.custom_minimum_size.x = 52
	readout.size_flags_horizontal = Control.SIZE_FILL
	slider.set_meta("readout", readout)
	slider.value_changed.connect(func(value: float): readout.text = "%.2f" % value; action_requested.emit(key, value))
	slider.changed.connect(func(): readout.text = "%.2f" % slider.value)
	_settings_widgets[key] = slider

func _option(parent: Control, text: String, key: String, labels: Array, values: Array) -> void:
	var row := HBoxContainer.new()
	parent.add_child(row)
	_label(row, text, 14, INK)
	var dropdown := OptionButton.new()
	dropdown.custom_minimum_size = Vector2(280, 36)
	for index in range(labels.size()):
		dropdown.add_item(str(labels[index]))
		dropdown.set_item_metadata(index, values[index])
	dropdown.item_selected.connect(func(index: int): action_requested.emit(key, dropdown.get_item_metadata(index)))
	row.add_child(dropdown)
	_settings_widgets[key] = dropdown

func _style(background: Color, border: Color, padding: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = background
	style.border_color = border
	style.set_border_width_all(1)
	style.set_corner_radius_all(3)
	style.content_margin_left = padding
	style.content_margin_right = padding
	style.content_margin_top = padding
	style.content_margin_bottom = padding
	return style

func _panel(rect: Rect2) -> void:
	draw_rect(rect, PANEL)
	draw_line(rect.position, rect.position + Vector2(rect.size.x, 0.0), Color(MUTED, 0.5), 1.0)
	draw_line(rect.position, rect.position + Vector2(0.0, 14.0 * _scale), CYAN, 2.0)

func _text(at: Vector2, text: String, font_size: int, color: Color) -> void:
	draw_string(_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, maxi(9, roundi(font_size * _scale)), color)

func _text_center(at: Vector2, text: String, font_size: int, color: Color) -> void:
	var actual: int = maxi(9, roundi(font_size * _scale))
	var width: float = _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, actual).x
	draw_string(_font, at - Vector2(width * 0.5, 0.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, actual, color)

func _bar(rect: Rect2, fraction: float, color: Color) -> void:
	draw_rect(rect, Color(MUTED, 0.22))
	draw_rect(Rect2(rect.position, Vector2(rect.size.x * clampf(fraction, 0.0, 1.0), rect.size.y)), color)

func _vector(value: Variant) -> String:
	if value is Vector3:
		return "[%+.0f %+.0f %+.0f]" % [value.x, value.y, value.z]
	return str(value)

func _gripped_esdf() -> bool:
	return _esdf_hud() and bool(state.get("propulsion_management", {}).get("mechanically_constrained", false))

func _tool_arc_hint() -> String:
	if _gripped_esdf():
		return "OUT OF ARC / MANUAL A G · C V"
	return "OUT OF ARC / Q TO ALIGN HULL" if _esdf_hud() else "OUT OF ARC / F TO ALIGN HULL"

func _off_view_hint() -> String:
	if _gripped_esdf():
		return "HULL OFF VIEW / T LOCK / MANUAL A G · C V"
	return "HULL HEADING OFF VIEW / T LOCK / Q ALIGN" if _esdf_hud() else "HULL HEADING OFF VIEW  /  R LOCK  /  F ALIGN"

func _esdf_hud() -> bool:
	return str(state.get("settings", {}).get("control_preset", "esdf")) == "esdf"

func _draw_esdf_engine(pad: float, y: float, s: float) -> void:
	var p: Dictionary = state.get("propulsion_management", {})
	var engaged: bool = bool(p.get("engaged", false))
	var inhibition: String = str(p.get("inhibition", ""))
	var setpoint: float = float(p.get("setpoint", 0.5))
	var actual: float = float(p.get("actual_output", 0.0))
	_text(Vector2(pad + 18.0 * s, y + 91.0 * s), "%s · SET %d%% · OUT %d%%" % ["ENGAGED" if engaged else "STANDBY", roundi(setpoint * 100.0), roundi(actual * 100.0)], 12, AMBER if engaged else MUTED)
	_bar(Rect2(pad + 18.0 * s, y + 98.0 * s, 326.0 * s, 7.0 * s), actual, AMBER)
	var constrained: bool = bool(p.get("mechanically_constrained", false))
	var retro: Dictionary = p.get("retrograde", {})
	var label_text: String = str(retro.get("status", "INACTIVE"))
	if not inhibition.is_empty():
		label_text = inhibition
	elif constrained:
		label_text = "GRIP — MAIN ENGINE INHIBITED"
	_text(Vector2(pad + 18.0 * s, y + 120.0 * s), label_text, 11, CYAN if bool(retro.get("ready", false)) else AMBER)
	if constrained:
		_text(Vector2(pad + 18.0 * s, y + 138.0 * s), "GRIP · PASSIVE ASSIST OFF · MANUAL RCS", 10, CYAN)
		_text(Vector2(pad + 18.0 * s, y + 153.0 * s), "RELEASE O, THEN DELIBERATELY RE-ENGAGE SHIFT", 9, MUTED)
		return
	var distance: float = float(p.get("ideal_burn_distance_m", -1.0))
	var turn: float = float(p.get("reorientation_estimate_m", p.get("reorientation_floor_m", 0.0)))
	var spool: float = float(p.get("spool_allowance_m", 0.0))
	var ideal: String = "%.0f m" % distance if distance >= 0.0 else "NO SETPOINT"
	_text(Vector2(pad + 18.0 * s, y + 138.0 * s), "IDEAL BURN %s · TURN ~%.0f · SPOOL ~%.0f m" % [ideal, turn, spool], 10, MUTED)
	_text(Vector2(pad + 18.0 * s, y + 153.0 * s), "WORLD SPEED · TURN/SPOOL ADVISORY ONLY", 9, MUTED)
