extends PanelContainer
## Editable staged queue, never emits automatic Continue.
signal requested(action: String, revision: int, id: int)
var _stack: VBoxContainer
var _status: Label
var _active: Label
var _handoff: Label
var _list: ItemList
var _buttons := {}
var _seen := -1

func _ready() -> void:
	name="FlightDirectorQueue"
	process_mode=Node.PROCESS_MODE_ALWAYS
	mouse_filter=Control.MOUSE_FILTER_STOP
	custom_minimum_size.x=342
	var skin := StyleBoxFlat.new()
	skin.bg_color=Color("10232def")
	skin.border_color=Color("3f737f")
	skin.set_border_width_all(1)
	skin.set_corner_radius_all(9)
	for side in [SIDE_TOP,SIDE_LEFT,SIDE_BOTTOM,SIDE_RIGHT]: skin.set_content_margin(side,9)
	add_theme_stylebox_override("panel",skin)
	_stack=VBoxContainer.new()
	add_child(_stack)
	_label("FLIGHT DIRECTOR  /  LOCAL QUEUE")
	_status=_label("Add legs using the controls on the left.")
	_status.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	_active=_label("No active leg")
	_list=ItemList.new()
	_list.name="PendingLegs"
	_list.custom_minimum_size=Vector2(320,133)
	_list.auto_height=false
	_list.mouse_filter=Control.MOUSE_FILTER_STOP
	_list.focus_mode=Control.FOCUS_NONE
	_list.item_selected.connect(func(_i): _selection())
	_stack.add_child(_list)
	_row([["Move ↑","up"],["Move ↓","down"],["Remove","remove"]])
	_row([["Continue","continue"],["STOP / SAFE","stop"],["Re-arm","rearm"]])
	_row([["Clear pending","clear"],["Close queue","close"]])
	_handoff=_label("")
	_handoff.name="CoastHandoff"
	_handoff.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	_handoff.add_theme_font_size_override("font_size",13)
	_handoff.hide()
	_label("One leg per Continue. Never auto-advances.")

func _process(_dt: float) -> void:
	var view := get_viewport_rect().size
	position=Vector2(maxf(24.0,view.x-size.x-24.0),maxf(116.0,(view.y-size.y)*0.46))

func _label(value: String) -> Label:
	var l := Label.new()
	l.text=value
	l.add_theme_color_override("font_color",Color("a2d8de"))
	_stack.add_child(l)
	return l

func _row(entries: Array) -> void:
	var row := HBoxContainer.new()
	_stack.add_child(row)
	for item: Array in entries:
		var b := Button.new()
		b.name="Queue_"+str(item[1])
		b.text=str(item[0])
		b.focus_mode=Control.FOCUS_NONE
		b.custom_minimum_size.y=34
		b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		b.pressed.connect(_press.bind(str(item[1])))
		_buttons[item[1]]=b
		row.add_child(b)

func _selected_id() -> int:
	var found := _list.get_selected_items()
	return int(_list.get_item_metadata(found[0])) if not found.is_empty() else 0

func _press(action: String) -> void:
	requested.emit(action,_seen,_selected_id())

func _selection() -> void:
	var which := _list.get_selected_items()
	_buttons.up.disabled=which.is_empty() or which[0]==0
	_buttons.down.disabled=which.is_empty() or which[0]==_list.item_count-1
	_buttons.remove.disabled=which.is_empty()

func _reading(sample: Dictionary) -> String:
	if sample.get("reference_state")=="locked":
		if sample.opening_m_s==null:
			return "%.1f m centre · direction unavailable" % float(sample.range_m)
		return "%.1f m centre · %+.2f m/s radial · %.2f m/s sideways" % [
			float(sample.range_m),float(sample.opening_m_s),float(sample.transverse_m_s)]
	if sample.get("world_speed_m_s")!=null:
		return "%.2f m/s world · %s" % [float(sample.world_speed_m_s),
			"no body reference" if sample.reference_state=="world" else "prior reference unavailable"]
	return "telemetry unavailable"

func _update_handoff(handoff: Dictionary) -> void:
	var terminal: Dictionary = handoff.get("terminal",{})
	_handoff.visible=not terminal.is_empty()
	if terminal.is_empty(): return
	var current: Dictionary = handoff.get("current",{})
	var delta: Dictionary = handoff.get("delta",{})
	var command_text := "neutral accepted" if terminal.neutral_demand and terminal.command_accepted else (
		"command not accepted" if not terminal.command_accepted else "demand was not neutral")
	var text_value := "Ended · %s (%s): %s\n%s · %s" % [
		str(terminal.leg.label),str(terminal.reason).replace("_"," "),_reading(terminal.sample),
		command_text,"not a hold"]
	if not current.is_empty():
		text_value+="\nNow: "+_reading(current)
	if not delta.is_empty():
		text_value+=" · %+.1f m since end" % float(delta.range_change_m)
		text_value+="\nPositive radial = opening. Clearance unknown."
	if _handoff.text!=text_value: _handoff.text=text_value

func refresh(s: Dictionary, flight: Dictionary, can_continue: bool, handoff: Dictionary = {}) -> void:
	if _seen!=int(s.revision):
		var selected := _selected_id()
		_list.clear()
		for row: Dictionary in s.rows:
			var label := "%s. %s" % [_list.item_count+1,str(row.label)]
			if not str(row.detail).is_empty(): label+=" · "+str(row.detail)
			var at := _list.add_item(label)
			_list.set_item_metadata(at,row.id)
			_list.set_item_tooltip(at,label+("\n"+str(row.target) if not str(row.target).is_empty() else ""))
			if row.id==selected: _list.select(at)
		_seen=s.revision
		_selection()
	_status.text=str(s.status)
	if s.blocked and not _status.text.begins_with("Disarmed"):
		_status.text="Disarmed. "+_status.text
	_active.text=("Active: %s · %d%%" % [s.active.label,roundi(float(flight.progress)*100.0)]) if not s.active.is_empty() else "No active leg"
	_buttons["continue"].disabled=s.blocked or not s.active.is_empty() or s.rows.is_empty() or not can_continue
	_buttons.rearm.disabled=not s.blocked or not s.active.is_empty() or not can_continue
	_buttons.clear.disabled=s.rows.is_empty()
	_update_handoff(handoff)
