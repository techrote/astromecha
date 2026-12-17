extends VBoxContainer
## Controls only. The rig owns admission and the maneuver owns no propulsion itself.
signal start_requested(kind: String, options: Dictionary)
signal button_requested(action: String)
var _radius: SpinBox
var _speed: SpinBox
var _arc: SpinBox
var _port: SpinBox
var _rise: SpinBox
var _gate: SpinBox
var _plane: OptionButton
var _reverse: CheckButton
var _state: Label
var _target: Label
var _speed_line: Label
var _start_buttons: Array[Button] = []
var _queue_button: Button
var _staging := false
var _options: Array[Control] = []
var _lock: Button
var _use_range: Button
var _range_m := -1.0
var _fire: Button

func _ready() -> void:
	name="AutopilotRoutines"
	_label(self,"AUTOPILOT ROUTINES")
	_state=_label(self,"Idle · main off")
	_target=_label(self,"Reference: none")
	_speed_line=_label(self,"World speed: —")
	var top := _row()
	_lock=_button(top,"Lock aimed body","routine_lock")
	_use_range=_button(top,"Use range","routine_range")
	_button(top,"STOP / SAFE","routine_stop")
	var orbit := _row()
	_radius=_number(orbit,"Radius m",10,400,1,91)
	_speed=_number(orbit,"Speed m/s",0.5,9,0.5,4)
	_arc=_number(orbit,"Arc °",5,360,5,45)
	var plane := _row()
	_plane=OptionButton.new()
	_plane.add_item("World horizontal")
	_plane.add_item("World vertical")
	_plane.focus_mode=Control.FOCUS_NONE
	plane.add_child(_plane)
	_options.append(_plane)
	_reverse=CheckButton.new()
	_reverse.text="Reverse"
	_reverse.focus_mode=Control.FOCUS_NONE
	plane.add_child(_reverse)
	_options.append(_reverse)
	_go(_row(),"Start circle / arc","circle")
	var step := _row()
	_port=_number(step,"Side m (+ right)",-10,10,0.5,3)
	_rise=_number(step,"Up m", -10,10,0.5,0)
	var actions := _row()
	_go(actions,"Start planar step","step")
	_go(actions,"Brake to world rest","match")
	_go(_row(),"Match locked body","match_body")
	var approach := _row()
	_gate=_number(approach,"Stand-off centre m",12,400,1,53)
	_go(approach,"Approach (RCS)","approach")
	var extra := _row()
	_fire=_button(extra,"FIRE (manual)","fire")
	_button(extra,"Back to mouse flight","routine_close")
	var nav := _row()
	_queue_button=_button(nav,"Open flight queue","queue_toggle")
	_button(nav,"Flight Console","console")
	_label(self,"Flight keys override. STOP cuts input, not inertia.")

func _row() -> HBoxContainer:
	var row := HBoxContainer.new()
	add_child(row)
	return row

func _label(parent: Control, words: String) -> Label:
	var label := Label.new()
	label.text=words
	label.add_theme_color_override("font_color",Color("a2d8de"))
	parent.add_child(label)
	return label

func _number(parent: Control, label: String, lo: float, hi: float, step: float, initial: float) -> SpinBox:
	var col := VBoxContainer.new()
	col.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	parent.add_child(col)
	_label(col,label)
	var spin := SpinBox.new()
	spin.min_value=lo
	spin.max_value=hi
	spin.step=step
	spin.value=initial
	col.add_child(spin)
	_options.append(spin)
	return spin

func _button(row: Control, label: String, id: String) -> Button:
	var b := Button.new()
	b.name="Routine_"+id
	b.text=label
	b.focus_mode=Control.FOCUS_NONE
	b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	b.custom_minimum_size.y=30
	b.pressed.connect(func():
		if id=="routine_range" and _range_m>=_radius.min_value and _range_m<=_radius.max_value:
			_radius.value=roundf(_range_m)
		else: button_requested.emit(id))
	row.add_child(b)
	return b

func _go(row: Control, label: String, id: String) -> void:
	var b := Button.new()
	b.name="Routine_"+id
	b.text=label
	b.focus_mode=Control.FOCUS_NONE
	b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	b.custom_minimum_size.y=30
	b.pressed.connect(_start.bind(id))
	row.add_child(b)
	_start_buttons.append(b)

func _start(id: String) -> void:
	# Commit edits even if the user just typed into a numeric field.
	for spin in [_radius,_speed,_arc,_port,_rise,_gate]: spin.apply()
	match id:
		"circle":
			start_requested.emit(id,{"radius_m":_radius.value,"speed_m_s":_speed.value,"arc_deg":_arc.value,
				"normal":Vector3.UP if _plane.selected==0 else Vector3.RIGHT,"direction":-1 if _reverse.button_pressed else 1})
		"step":
			start_requested.emit(id,{"offset_m":Vector2(_port.value,_rise.value)})
		"approach":
			start_requested.emit(id,{"stand_off_m":_gate.value})
		"match", "match_body":
			start_requested.emit(id,{})

func queue_mode(staging: bool) -> void:
	_staging=staging
	_queue_button.text="Close flight queue" if staging else "Open flight queue"
	var labels := ["Add arc","Add planar step","Add world brake","Add body match","Add RCS approach"] if staging else ["Start circle / arc","Start planar step","Brake to world rest","Match locked body","Approach (RCS)"]
	for i in range(_start_buttons.size()): _start_buttons[i].text=labels[i]

func refresh(run: Dictionary, target: String, data: Dictionary, can_start: bool) -> void:
	var busy: bool=run.active
	_range_m=float(data.get("range_m",-1.0)) if data.get("range_m")!=null else -1.0
	var world: Variant = data.get("world_speed_m_s")
	var relative: Variant = data.get("relative_speed_m_s")
	_speed_line.text=("World %.2f m/s" % float(world)) if world!=null else "World speed: —"
	if relative!=null: _speed_line.text+=" · relative %.2f" % float(relative)
	if run.kind=="step" and run.elapsed_s>0.0: _speed_line.text+=" · axial %+.2f m" % float(run.axial_coast_m)
	var name: String = str(run.kind).capitalize()
	if run.kind=="match": name="Match body" if run.matching_body else "World brake"
	if run.kind=="approach" and busy: name=str(run.reason).replace("_"," ").capitalize()
	_state.text=("%s · %d%% · %.1fs" % [("Acquiring arc" if run.reason=="approach" else name),roundi(float(run.progress)*100.0),float(run.elapsed_s)]
		if busy else str(run.reason).replace("_"," ").capitalize())
	if not busy and run.reason=="complete":
		_state.text="%s complete · %.1fs" % [name, float(run.elapsed_s)]
	_target.text="Reference: " + target
	_lock.disabled=busy or not can_start
	_use_range.disabled=busy or not can_start or _range_m<_radius.min_value or _range_m>_radius.max_value
	_fire.disabled=not busy
	for i in range(_start_buttons.size()): _start_buttons[i].disabled=(busy and not _staging) or not can_start or (i in [0,3,4] and _range_m<0.0)
	for widget in _options:
		if widget is SpinBox: widget.editable=not busy
		elif widget is BaseButton: widget.disabled=busy
