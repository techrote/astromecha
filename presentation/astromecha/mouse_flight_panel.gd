extends PanelContainer
## Session-only mouse alternative; emits bounded pilot intent, never physics changes.
signal requested(action: String)
const DURATIONS: Array[float] = [0.25, 0.75, 1.5, 3.0]
var duration_index: int = 1
var buttons: Dictionary = {}
var status: Label
const ROUTINES = preload("res://presentation/astromecha/autopilot_panel.gd")
var routines: Control
var _manual: VBoxContainer
var _boost_row: HBoxContainer
const BOOST_BUTTONS: Array[String] = ["boost_port", "boost_starboard", "boost_up", "boost_down"]
signal routine_start(kind: String, options: Dictionary)

func _ready() -> void:
	name = "MouseFlightPanel"
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	custom_minimum_size.x = 290.0
	var skin := StyleBoxFlat.new()
	skin.bg_color = Color("10232def")
	skin.border_color = Color("3f737f")
	skin.set_border_width_all(1)
	skin.set_corner_radius_all(9)
	skin.content_margin_left = 8
	skin.content_margin_right = 8
	skin.content_margin_top = 6
	skin.content_margin_bottom = 6
	add_theme_stylebox_override("panel", skin)
	var stack := VBoxContainer.new()
	add_child(stack)
	_manual = VBoxContainer.new()
	stack.add_child(_manual)
	routines = ROUTINES.new()
	stack.add_child(routines)
	routines.hide()
	routines.start_requested.connect(func(kind, options): routine_start.emit(kind, options))
	routines.button_requested.connect(func(id): requested.emit(id))
	var heading := Label.new()
	heading.text = "MOUSE FLIGHT  /  ESDF"
	heading.add_theme_color_override("font_color", Color("9aebee"))
	_manual.add_child(heading)
	status = Label.new()
	_manual.add_child(status)
	_row(_manual, [["Arm", "arm"], ["CUT / SAFE", "cut"], ["Console", "console"]])
	_row(_manual, [["Engine toggle", "toggle"], ["−2.5%", "less"], ["+2.5%", "more"]])
	_row(_manual, [["Pulse 0.75 s", "duration"], ["Damp", "damp"], ["Acro", "acro"]])
	_row(_manual, [["Port", "port"], ["Starboard", "starboard"], ["Up", "up"], ["Down", "down"]])
	_boost_row = _row(_manual, [["Boost ←", "boost_port"], ["Boost →", "boost_starboard"],
		["Boost ↑", "boost_up"], ["Boost ↓", "boost_down"]])
	_boost_row.hide()
	_row(_manual, [["Yaw ←", "yaw_left"], ["Yaw →", "yaw_right"], ["Nose ↑", "pitch_up"], ["Nose ↓", "pitch_down"]])
	_row(_manual, [["Roll ←", "roll_left"], ["Roll →", "roll_right"], ["Align", "align"]])
	_row(_manual, [["Aim centre", "center"], ["Tool", "tool"], ["FIRE", "fire"], ["Time 1 shot", "time_shot"]])
	_row(_manual, [["Lock aim", "rope_aim"], ["Hook/Drop", "rope_hook"], ["Reel", "rope_reel"], ["Pay out", "rope_pay"]])
	_row(_manual, [["Ghost lead", "ghost_lead"], ["Autopilot routines", "routine_open"], ["Return to keyboard", "off"]])
	var help := Label.new()
	help.text = "Click scene to aim. Reel uses Pulse time."
	help.add_theme_color_override("font_color", Color("9dbac4"))
	_manual.add_child(help)

func show_routines(show: bool) -> void:
	_manual.visible=not show
	routines.visible=show
	reset_size.call_deferred()

func _process(_delta: float) -> void:
	position = Vector2(23.0, maxf(112.0, (get_viewport_rect().size.y - size.y) * 0.49))

func _row(stack: VBoxContainer, entries: Array) -> HBoxContainer:
	var row := HBoxContainer.new()
	stack.add_child(row)
	for entry: Array in entries:
		var button := Button.new()
		var id: String = str(entry[1])
		button.name = "Mouse_" + id
		button.text = str(entry[0])
		button.focus_mode = Control.FOCUS_NONE
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.custom_minimum_size.y = 31
		button.pressed.connect(_clicked.bind(id))
		buttons[id] = button
		row.add_child(button)
	return row

func _clicked(id: String) -> void:
	if id == "duration":
		duration_index = (duration_index + 1) % DURATIONS.size()
		buttons.duration.text = "Pulse %s s" % str(DURATIONS[duration_index])
		return
	requested.emit(id)

func duration() -> float:
	return DURATIONS[duration_index]

func update_status(armed: bool, main: bool, setpoint: float, gripped: bool, rope: Dictionary = {}, rope_live: bool = true, timing: Dictionary = {}, ghost: bool = false) -> void:
	if not is_instance_valid(status):
		return
	status.text = "%s   ·   %s   ·   SET %.1f%%" % [
		"ARMED" if armed else "SAFE", "GRIP" if gripped else ("MAIN ON" if main else "MAIN OFF"), setpoint * 100.0]
	for id: String in ["toggle", "less", "more", "port", "starboard", "up", "down",
			"yaw_left", "yaw_right", "pitch_up", "pitch_down", "roll_left", "roll_right", "align", "fire"]:
		buttons[id].disabled = not armed or (gripped and id in ["toggle", "align"])
	buttons.arm.disabled = armed
	var attached := bool(rope.get("attached", false))
	buttons.rope_aim.text = "Aim set" if bool(rope.get("panel_aim_locked", false)) else "Lock aim"
	buttons.rope_hook.text = "Drop" if attached else "Hook"
	buttons.rope_aim.disabled = not rope_live or gripped
	buttons.rope_hook.disabled = not rope_live or (gripped and not attached)
	buttons.rope_reel.disabled = not rope_live or not attached
	buttons.rope_pay.disabled = not rope_live or not attached
	var timing_armed := bool(timing.get("armed", false))
	buttons.time_shot.text = "Cancel %.1f s" % float(timing.get("seconds", 0.0)) if timing_armed else "Time 1 shot"
	buttons.time_shot.disabled = not rope_live or (not attached and not timing_armed)
	buttons.ghost_lead.text = "Ghost on" if ghost else "Ghost lead"
	buttons.ghost_lead.disabled = not rope_live

func update_boosts(enabled: bool, ready: bool) -> void:
	if not is_instance_valid(_boost_row):
		return
	if _boost_row.visible != enabled:
		_boost_row.visible = enabled
		reset_size.call_deferred()
	for action in BOOST_BUTTONS:
		buttons[action].disabled = not ready
