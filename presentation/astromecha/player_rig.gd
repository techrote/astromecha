extends Node3D
## Input and presentation authority, deliberately separate from physical movement.
## Nothing here writes spacecraft transform, orientation or velocity.

signal reset_requested(density: String)
signal profile_requested(profile_id: String)
signal capture_requested(enabled: bool)
signal tool_fired(receipt: Dictionary)
signal arm_laboratory_requested(scenario: String)

const VISUAL = preload("res://presentation/astromecha/mecha_visual.gd")
const HUD = preload("res://presentation/astromecha/flight_hud.gd")
const TOOL = preload("res://presentation/astromecha/blast_tool.gd")
const GHOST_LEAD = preload("res://presentation/astromecha/fragment_lead_guide.gd")
const AUDIO = preload("res://presentation/astromecha/flight_audio.gd")
const CAMERA_CONTROLLER = preload("res://presentation/astromecha/camera_controller.gd")
const ESDF = preload("res://gameplay/astromecha/flight/propulsion_management.gd")
const DEFAULTS: Dictionary = {
	"keyboard_toggle_hold": false, "control_preset": "esdf", "rotation_frame": "hull", "ctrl_descent": false,
	"invert_y": false, "mouse_sensitivity": 1.0, "follow_hull": false,
	"controller_deadzone": 0.14, "controller_curve": 1.55, "controller_invert_y": false,
	"translation_assist": false, "rotation_assist": true,
	"assist_strength": 1.0, "precision_scale": 0.24,
	"camera_distance": 24.0, "orbit_sensitivity": 1.0,
	"audio_level": 0.65, "landmark_markers": true, "translation_frame": "hull",
	"responsive_rotation": true, "starfield": false, "wheel_throttle": false,
	"alignment_activation": "hold", "camera_follow": "rigid", "flight_vector_readout": false, "side_boost_enabled": false,
	"camera_omega": 3.5, "camera_damping": 1.0, "camera_max_displacement": 3.0,
}

var ship: RigidBody3D
var field: Node3D
var artwork: Node3D
var tool: Node3D
var hud: Control
var _ghost_lead: Control
var _ghost_lead_enabled: bool = false
var camera: Camera3D
var camera_controller: RefCounted
var machinery_audio: AudioStreamPlayer
var settings: Dictionary = DEFAULTS.duplicate(true)
var _view_launch_originals: Dictionary = {}
var mode: String = "assisted"
var main_throttle: float = 0.0 # legacy only
var engine_management = ESDF.new()
var _retro_held: bool = false
var _retro_blocked: bool = false
var _retro_ready: bool = false
var _retro_status: String = "INACTIVE"
var _retro_direction := Vector3.ZERO
var _retro_error: float = PI
var _retro_cutoff_speed: float = 0.18
var _pointer_was_captured: bool = false
var capturing: bool = false
var menu_open: bool = false
var automation_enabled: bool = false
var aim_stick: Vector2 = Vector2.ZERO
var selected_target: RigidBody3D
var reference_assist: bool = false
var last_command: Dictionary = {}
var last_command_receipt: Dictionary = {}
var _initialized: bool = false
var _sequence: int = 0
var _orbit_yaw: float = 0.0
var _orbit_pitch: float = 0.0
var _freelook: bool = false
var _camera_initialized: bool = false
var _camera_blocked: bool = false
var _camera_reference_basis: Basis = Basis.IDENTITY
var _recovery_camera: bool = false
var _frame_ms: float = 16.67
var _pending_fire: bool = false
var _initial_target_pending: bool = true
var _save_due: float = -1.0
var _last_notice_shot: int = -1
var _last_status: Dictionary = {}
var _input_armed: bool = true
var _main_inhibited: bool = false
var _camera_recenter_pending: bool = false
var _camera_recenter_goal: Basis = Basis.IDENTITY
var _camera_arm_length: float = 0.0
var _alignment_latched: bool = false
var _alignment_active: bool = false
var _alignment_release_required: bool = false
var _alignment_interrupted: bool = false
var _alignment_status: String = "INACTIVE"
var _alignment_target_world: Vector3 = Vector3.ZERO
var _alignment_target_valid: bool = false
var _alignment_target_retained: bool = false
var _alignment_direction: Vector3 = Vector3.FORWARD
var _alignment_error: float = 0.0
var _aim_revision: int = 0
var _alignment_target_revision: int = -1

const SIDE_BOOST = preload("res://gameplay/astromecha/flight/side_boost.gd")
var _side_boost_enabled: bool = false
var _side_boost_request := Vector3.ZERO
var _side_boost_request_left_s: float = 0.0

const MOUSE_FLIGHT_PANEL = preload("res://presentation/astromecha/mouse_flight_panel.gd")
var mouse_flight_panel: Control
const ESDF_HELD := [KEY_E, KEY_D, KEY_F, KEY_S, KEY_SPACE, KEY_Z, KEY_CTRL, KEY_V, KEY_C, KEY_A, KEY_G, KEY_W, KEY_R]
const LEGACY_HELD := [KEY_W, KEY_SHIFT, KEY_Z, KEY_S, KEY_A, KEY_D, KEY_SPACE, KEY_CTRL, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_Q, KEY_E, KEY_V]
var _latched_keys: Dictionary = {}
var _mouse_panel_enabled: bool = false
var _mouse_panel_armed: bool = false
var _mouse_panel_translation: Vector3 = Vector3.ZERO
var _mouse_panel_rotation: Vector3 = Vector3.ZERO
var _mouse_panel_translation_left: Vector3 = Vector3.ZERO
var _mouse_panel_rotation_left: Vector3 = Vector3.ZERO
var _mouse_panel_align_left: float = 0.0
var _mouse_panel_generation: int = -1
const FLIGHT_OBSERVATION = preload("res://gameplay/astromecha/flight/flight_observation.gd")
const AUTOPILOT = preload("res://gameplay/astromecha/flight/flight_routine.gd")
const ROUTINE_OVERRIDE_KEYS = [KEY_SHIFT,KEY_E,KEY_D,KEY_F,KEY_S,KEY_SPACE,KEY_Z,KEY_CTRL,
	KEY_V,KEY_C,KEY_A,KEY_G,KEY_W,KEY_R,KEY_X,KEY_Q,KEY_U]
var _routine = AUTOPILOT.new()
var _routine_target: WeakRef
var _routine_lock_pending := false
const DIRECTOR_QUEUE = preload("res://gameplay/astromecha/flight/director_queue.gd")
const DIRECTOR_COAST = preload("res://gameplay/astromecha/flight/director_coast.gd")
const DIRECTOR_PANEL = preload("res://presentation/astromecha/director_queue_panel.gd")
var _director = DIRECTOR_QUEUE.new()
var _director_panel: Control
var _queue_open := false
var _queue_launching := false
var _director_lock_revision := 0
var _director_session := Crypto.new().generate_random_bytes(16).hex_encode()
var _director_terminal: Dictionary = {}

func get_director_queue() -> Dictionary:
	return _director.snapshot()

func _queue_coast(row: Dictionary) -> Dictionary:
	var identity := {"session":_director_session,"tick":Engine.get_physics_frames(),
		"leg_id":row.get("id",0),"generation":ship.generation if is_instance_valid(ship) else -1,
		"queued_generation":row.get("generation",-1),"queue_revision":_director.revision,
		"target_id":row.get("target_id",0),"lock_revision":row.get("lock_revision",-1),
		"current_lock_revision":_director_lock_revision}
	var motion := {}
	if is_instance_valid(ship):
		motion={"position":ship.global_position,"velocity":ship.linear_velocity}
		var target := _routine_selected_reference()
		if target!=null and target.get_instance_id()==identity.target_id and identity.lock_revision==_director_lock_revision:
			motion.reference=target.global_position
			motion.reference_velocity=target.linear_velocity
	return DIRECTOR_COAST.sample(identity,motion)

func get_director_handoff() -> Dictionary:
	# Current is a read on the latest observed physics tick, not a render-frame
	# or screenshot timestamp. Keep the terminal receipt immutable.
	var terminal := _director_terminal.duplicate(true)
	var current: Dictionary = _queue_coast(terminal.leg) if not terminal.is_empty() else {}
	return {"terminal":terminal,"current":current,
		"delta":DIRECTOR_COAST.compare(terminal.get("sample",{}),current)}

func _render_queue() -> void:
	if not is_instance_valid(_director_panel): return
	_director_panel.visible=_queue_open and _mouse_panel_enabled and not menu_open and mouse_flight_panel.routines.visible
	if _director_panel.visible:
		_director_panel.refresh(_director.snapshot(),get_flight_routine(),_routine_can_run() and not _routine.active,get_director_handoff())

func _queue_toggle(to: bool) -> void:
	if not to:
		_director.disarm("queue_closed")
		if not _director.snapshot().active.is_empty(): stop_flight_routine("queue_closed")
	_queue_open=to
	mouse_flight_panel.routines.queue_mode(to)
	_render_queue()

func _queue_event(event: String, verdict: String, row: Dictionary = {}, sample: Dictionary = {}) -> void:
	var data := {"event":event,"reason":verdict,"leg_id":row.get("id",0),"kind":row.get("kind",""),
		"target_id":row.get("target_id",0),"queue_revision":_director.revision,"tick":Engine.get_physics_frames(),
		"session":_director_session,"lock_revision":row.get("lock_revision",-1)}
	if is_instance_valid(ship): data.generation=ship.generation
	if not sample.is_empty():
		data.observation=sample
		data.leg_options=row.get("options",{})
		data.world_speed_m_s=sample.world_speed_m_s
		if sample.reference_state=="locked":
			data.range_m=sample.range_m
			data.relative_m_s=sample.relative_m_s
	data.command_accepted=_director_terminal.get("command_accepted",false) if event=="finished" else null
	data.neutral_demand=_director_terminal.get("neutral_demand",false) if event=="finished" else null
	print("FLIGHT_QUEUE ",JSON.stringify(data))

func _queue_finish(why: String) -> void:
	var row: Dictionary = _director.finish(why)
	if row.is_empty(): return
	var sample := _queue_coast(row)
	var accepted: bool = bool(last_command_receipt.get("accepted",false))
	var neutral: bool = last_command.get("translation",Vector3.INF)==Vector3.ZERO \
		and last_command.get("main_throttle",-1.0)==0.0 and last_command.get("rotation",Vector3.INF)==Vector3.ZERO
	_director_terminal={"leg":row.duplicate(true),"sample":sample,"reason":why,
		"command_accepted":accepted,"neutral_demand":neutral}
	_queue_event("finished",why,row,sample)

func _queue_warn(why: String) -> void:
	notify("Flight queue: "+why.replace("_"," "),3.5)

func _director_action(action: String, expected: int, id: int) -> void:
	if not _queue_open or not _mouse_panel_live(): return
	match action:
		"stop":
			_director.disarm("manual_stop")
			_mouse_panel_stop("DIRECTOR STOP — RE-ARM")
			return
		"close":
			_queue_toggle(false)
			return
		"rearm":
			if not _routine_can_run() or _routine.active or _routine_held_key(): return
			var result: Dictionary=_director.rearm(expected)
			if not result.ok: _queue_warn(result.reason)
			return
		"continue":
			if not _routine_can_run() or _routine.active or _routine_held_key(): return
			var target := _routine_selected_reference()
			var check: Dictionary=_director.inspect_next(expected,ship.generation,
				target.get_instance_id() if target!=null else 0,_director_lock_revision)
			if not check.ok:
				if check.reason in ["stale ship generation","stale reference lock"]: _director.disarm(check.reason)
				_queue_event("refused",check.reason)
				_queue_warn(check.reason)
				return
			var leg: Dictionary=check.leg
			var entry_sample := _queue_coast(leg)
			var native_kind: String="match" if leg.kind=="match_body" else leg.kind
			_queue_launching=true
			var started:=start_flight_routine(native_kind,leg.options,target if leg.target_id!=0 else null)
			_queue_launching=false
			if not started:
				_director.disarm(_routine.reason)
				_queue_event("refused",_routine.reason,leg)
				_queue_warn(_routine.reason)
			elif not _director.commit_start(expected,int(leg.id)):
				stop_flight_routine("queue_revision_changed")
				_director.disarm("queue_revision_changed")
				_queue_event("refused","queue_revision_changed",leg)
			else:
				_queue_event("started","explicit_continue",leg,entry_sample)
			return
		_:
			var edit: Dictionary=_director.edit(expected,action,id)
			if not edit.ok: _queue_warn(edit.reason)


func get_flight_routine() -> Dictionary:
	return {"active":_routine.active,"kind":_routine.kind,"reason":_routine.reason,
		"progress":_routine.progress,"elapsed_s":_routine.elapsed_s,
		"axial_coast_m":_routine.axial_coast_m,"matching_body":_routine.matching_body,"stand_off_m":_routine.stand_off_m}

func _routine_held_key() -> bool:
	for key: int in ROUTINE_OVERRIDE_KEYS:
		if Input.is_physical_key_pressed(key): return true
	return false

func _routine_can_run() -> bool:
	return _mouse_panel_live() and mode in ["acro","assisted"] and not _mechanical_grip_active()

func start_flight_routine(kind: String, options: Dictionary, reference: Variant = null) -> bool:
	# Same explicitly opted-in, focused local session for UI and GDScript. No IPC.
	if _routine.active or (_queue_open and not _queue_launching) or not _routine_can_run() or _routine_held_key():
		return false
	if not _routine.start(kind,options,ship,reference):
		return false
	var focus := get_viewport().gui_get_focus_owner()
	if focus is LineEdit: focus.release_focus()
	# Clear prior manual pulses without cutting the just-admitted routine.
	_latched_keys.clear()
	tool.cancel_timing("ROUTINE STARTED")
	var tether := _tether()
	if is_instance_valid(tether):
		tether.clear_panel_controls()
	_mouse_panel_armed=false
	_mouse_panel_translation=Vector3.ZERO
	_mouse_panel_rotation=Vector3.ZERO
	_mouse_panel_translation_left=Vector3.ZERO
	_mouse_panel_rotation_left=Vector3.ZERO
	_mouse_panel_align_left=0.0
	_pending_fire=false
	_routine_lock_pending=false
	engine_management.cut("AUTOPILOT OWNS MOVEMENT — MANUAL MAIN OFF")
	_clear_alignment(true)
	_sequence=maxi(_sequence,int(ship.last_sequence))
	return true

func stop_flight_routine(reason: String = "cancelled") -> void:
	if not _routine.active: return
	_routine.stop(reason)
	_cut_esdf("AUTOPILOT STOP — RE-ARM")

func _routine_selected_reference() -> RigidBody3D:
	var target: RigidBody3D = _routine_target.get_ref() as RigidBody3D if _routine_target!=null else null
	return target if is_instance_valid(target) and not target.is_queued_for_deletion() else null

func _start_panel_routine(kind: String, options: Dictionary) -> void:
	if not _mouse_panel_live(): return
	var target: RigidBody3D = _routine_selected_reference() if kind in ["circle","match_body","approach"] else null
	if _queue_open:
		var staged: Dictionary=_director.append(_director.revision,kind,options,ship.generation,
			target.get_instance_id() if target!=null else 0,_director_lock_revision,
			_target_name(target,field.get_landmarks()) if target!=null else "")
		if not staged.ok: _queue_warn(staged.reason)
		return
	if kind in ["match_body","approach"] and target==null:
		notify("Lock a body before matching or approaching it.",3.0)
		return
	if not start_flight_routine("match" if kind=="match_body" else kind,options,target):
		notify("Routine refused. Check reference, range, flight mode and held controls.",4.0)

func _refresh_routine_reference() -> void:
	# Called only following the next actual tool tick. Do not fall back to a
	# previous hit or a nearest landmark after the cursor has moved.
	_routine_lock_pending=false
	_routine_target=null
	if not _routine_can_run(): return
	var body: Object = tool.current_hit.get("collider")
	if is_instance_valid(body) and body is RigidBody3D and body!=ship and not body.is_queued_for_deletion() \
			and tool.lab_aim_tick==Engine.get_physics_frames() and tool.lab_view_hit_id==body.get_instance_id():
		_routine_target=weakref(body)
		notify("Routine reference locked: "+_target_name(body,field.get_landmarks()))
	else:
		notify("No body at the current aim point.",3.0)


func _mouse_panel_set_enabled(enabled: bool) -> void:
	if not enabled:
		_ghost_lead_enabled = false
		if is_instance_valid(_ghost_lead):
			_ghost_lead.reset()
	_latched_keys.clear()
	_cancel_side_boost()
	_mouse_panel_stop("MOUSE PANEL CHANGED — RE-ARM")
	_mouse_panel_enabled = enabled and _is_esdf() and not automation_enabled
	mouse_flight_panel.visible = _mouse_panel_enabled and not menu_open
	if _mouse_panel_enabled:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		notify("Mouse flight is SAFE. Click Arm, aim in the scene, then use FIRE.")
	elif not menu_open and not enabled:
		_set_menu(true)

func _mouse_panel_stop(reason: String) -> void:
	if not _mouse_panel_enabled:
		return
	_mouse_panel_armed = false
	_routine_lock_pending=false
	_mouse_panel_translation = Vector3.ZERO
	_mouse_panel_rotation = Vector3.ZERO
	_mouse_panel_translation_left = Vector3.ZERO
	_mouse_panel_rotation_left = Vector3.ZERO
	_mouse_panel_align_left = 0.0
	_pending_fire = false
	if _mouse_panel_enabled:
		_cut_esdf(reason)

func _mouse_panel_live() -> bool:
	return (_mouse_panel_enabled and _is_esdf() and not automation_enabled and _initialized
		and is_instance_valid(ship) and not menu_open and not get_tree().paused
		and (DisplayServer.get_name() == "headless" or get_window().has_focus()))

func _tether() -> Node:
	return get_parent().get_node_or_null("TraversalTether") if get_parent() != null else null

func _update_ghost_lead(delta: float) -> void:
	if not _ghost_lead_enabled or not is_instance_valid(_ghost_lead):
		return
	var subject: Dictionary = {}
	var live := _tether_panel_live() and not _freelook and is_instance_valid(camera)
	if live:
		var tether: Node = _tether()
		if is_instance_valid(tether):
			subject = tether.timing_subject()
	var body = subject.get("body")
	var cell: int = int(subject.get("cell_id", -1))
	if not is_instance_valid(body) or not body.is_inside_tree() or not bool(body.get("is_fragment")) or int(body.get("generation")) != int(subject.get("generation", -1)) or cell < 0 or body.get_cell(cell).is_empty():
		_ghost_lead.reset()
		return
	# Centre tracks chunk translation rather than a point spun by its angular velocity.
	_ghost_lead.sample(camera, body.get_instance_id(), body.center_world(), delta, true)

func _tether_panel_live() -> bool:
	return _mouse_panel_live() and _mouse_panel_armed and ship.generation == _mouse_panel_generation and not _routine.active

func _mouse_panel_request(action: String) -> void:
	match action:
		"routine_open":
			if _mouse_panel_live():
				_mouse_panel_stop("ROUTINES OPEN — MANUAL SAFE")
				mouse_flight_panel.show_routines(true)
			return
		"queue_toggle":
			if _mouse_panel_live() and mouse_flight_panel.routines.visible: _queue_toggle(not _queue_open)
			return
		"routine_close":
			_queue_toggle(false)
			_mouse_panel_stop("ROUTINES CLOSED — RE-ARM")
			mouse_flight_panel.show_routines(false)
			return
		"routine_lock":
			if not _routine.active and _routine_can_run():
				_clear_alignment(true)
				_director_lock_revision+=1
				_routine_target=null
				_routine_lock_pending=true
			return
		"routine_stop":
			_mouse_panel_stop("AUTOPILOT CANCELLED — RE-ARM")
			return
	if _routine.active and action not in ["off","console","cut"]:
		if action=="fire" and _routine_can_run():
			_pending_fire=true
		return
	if action == "off":
		_mouse_panel_set_enabled(false)
		return
	if action == "console":
		_set_menu(true)
		return
	if action == "cut":
		_mouse_panel_stop("PANEL CUT — RE-ARM")
		return
	if not _mouse_panel_live():
		return
	match action:
		"arm":
			_mouse_panel_stop("ARMED — ENGINE STILL OFF")
			_mouse_panel_generation = ship.generation
			_mouse_panel_armed = true
			return
		"acro", "damp":
			_set_mode("acro" if action == "acro" else "assisted")
			return
		"center":
			_reset_steering()
			return
		"tool":
			tool.cycle_mode()
			notify(str(tool.get_status().label))
			return
	if not _mouse_panel_armed or ship.generation != _mouse_panel_generation:
		return
	var seconds: float = mouse_flight_panel.duration()
	match action:
		"rope_aim", "rope_hook", "rope_reel", "rope_pay":
			var tether: Node = _tether()
			if is_instance_valid(tether) and _tether_panel_live():
				tether.queue_panel(action, seconds)
		"boost_port", "boost_starboard", "boost_up", "boost_down":
			var directions: Dictionary = {
				"boost_port": Vector3.LEFT, "boost_starboard": Vector3.RIGHT,
				"boost_up": Vector3.UP, "boost_down": Vector3.DOWN}
			if _side_boost_live(true):
				_request_side_boost(directions[action])
		"toggle":
			if not _mechanical_grip_active():
				engine_management.toggle(false, false)
		"less", "more":
			engine_management.tap_adjust(1 if action == "more" else -1)
		"ghost_lead":
			_ghost_lead_enabled = not _ghost_lead_enabled
			_ghost_lead.reset()
			notify("GHOST LEAD " + ("ON / HOOK A CHUNK" if _ghost_lead_enabled else "OFF"), 3.0)
		"time_shot":
			var tether: Node = _tether()
			if is_instance_valid(tether) and _tether_panel_live():
				tool.toggle_timing(tether.timing_subject(), _aim_screen())
		"fire":
			_pending_fire = true
		"align":
			if not _mechanical_grip_active():
				_mouse_panel_align_left = seconds
		"port", "starboard":
			_mouse_panel_translation.x = 1.0 if action == "starboard" else -1.0
			_mouse_panel_translation_left.x = seconds
		"up", "down":
			_mouse_panel_translation.y = 1.0 if action == "up" else -1.0
			_mouse_panel_translation_left.y = seconds
		"pitch_up", "pitch_down":
			_mouse_panel_rotation.x = 1.0 if action == "pitch_down" else -1.0
			_mouse_panel_rotation_left.x = seconds
		"yaw_left", "yaw_right":
			_mouse_panel_rotation.y = 1.0 if action == "yaw_left" else -1.0
			_mouse_panel_rotation_left.y = seconds
		"roll_left", "roll_right":
			_mouse_panel_rotation.z = 1.0 if action == "roll_left" else -1.0
			_mouse_panel_rotation_left.z = seconds

func _mouse_panel_command(delta: float) -> Dictionary:
	if (_mouse_panel_armed or engine_management.engaged) and (not _mouse_panel_live() or ship.generation != _mouse_panel_generation):
		_mouse_panel_stop("MOUSE PANEL SAFE — RE-ARM")
	if not _mouse_panel_armed:
		return _esdf_safe_command()
	var t := Vector3.ZERO
	var r := Vector3.ZERO
	for i: int in range(3):
		if _mouse_panel_translation_left[i] > 0.0:
			t[i] = _mouse_panel_translation[i]
			_mouse_panel_translation_left[i] = maxf(0.0, _mouse_panel_translation_left[i] - delta)
		if _mouse_panel_rotation_left[i] > 0.0:
			r[i] = _mouse_panel_rotation[i]
			_mouse_panel_rotation_left[i] = maxf(0.0, _mouse_panel_rotation_left[i] - delta)
	var align: bool = _mouse_panel_align_left > 0.0
	_mouse_panel_align_left = maxf(0.0, _mouse_panel_align_left - delta)
	return _read_esdf_command(delta, true, t, r, align)

func _unhandled_input(event: InputEvent) -> void:
	if _mouse_panel_live() and event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		var half: Vector2 = get_viewport().get_visible_rect().size * 0.5
		if half.x > 0.0 and half.y > 0.0:
			_clear_alignment()
			aim_stick = ((event.position - half) / half).clamp(Vector2(-0.92, -0.92), Vector2(0.92, 0.92))
			_aim_revision += 1
			if not mouse_flight_panel.routines.visible:
				_select_target()
			get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and _initialized and not automation_enabled:
		_mouse_panel_stop("FOCUS LOST — RE-ARM")
		_handle_focus_loss.call_deferred()

func _handle_focus_loss() -> void:
	_mouse_panel_stop("FOCUS LOST — RE-ARM")
	_cut_esdf("FOCUS LOST — RE-ENGAGE")
	main_throttle = 0.0
	_reset_steering()
	_pending_fire = false
	_freelook = false
	if camera_controller != null:
		camera_controller.clear_transient_input()
	_input_armed = false
	_main_inhibited = true
	if is_instance_valid(tool):
		tool.aim_override_enabled = false
	if DisplayServer.get_name() != "headless" and not menu_open:
		_set_menu(true)
		notify("Window focus lost. Release flight controls, then resume.", 6.0)

func _ready() -> void:
	name = "PlayerRig"
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_physics_priority = 0
	if is_instance_valid(ship) and not _initialized:
		_finish_setup()

func setup(body: RigidBody3D, asteroid_field: Node3D) -> void:
	ship = body
	field = asteroid_field
	if is_inside_tree():
		_finish_setup()

func _finish_setup() -> void:
	if _initialized:
		return
	_initialized = true
	_load_settings()
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--cinematic-camera"):
		_view_launch_originals.camera_follow = settings.camera_follow
		settings.camera_follow = "cinematic"
	if args.has("--side-boosts"):
		_view_launch_originals.side_boost_enabled = settings.side_boost_enabled
		settings.side_boost_enabled = true
	if args.has("--flight-readout"):
		_view_launch_originals.flight_vector_readout = settings.flight_vector_readout
		settings.flight_vector_readout = true
	if args.has("--legacy-controls") or args.has("--astromecha-smoke"):
		settings.control_preset = "legacy"
		settings.translation_frame = "camera"
		settings.translation_assist = true
	elif args.has("--esdf-controls"):
		settings.control_preset = "esdf"
		settings.translation_frame = "hull"
		settings.rotation_frame = "hull"
		settings.translation_assist = false
		settings.rotation_assist = true
	mode = "acro" if _is_esdf() else "assisted"
	if _is_esdf():
		# A fresh session starts in Acro. Persisted flags from a prior Assisted
		# or Manual session must match that advertised inertial/rate policy.
		settings.translation_assist = false
		settings.rotation_assist = true
	artwork = VISUAL.new()
	ship.add_child(artwork)
	artwork.build()
	camera = Camera3D.new()
	camera.name = "ChaseCamera"
	camera.fov = 64.0
	camera.near = 0.18
	camera.far = 5000.0
	camera.current = true
	camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(camera)
	camera_controller = CAMERA_CONTROLLER.new()
	camera_controller.initialize(camera, ship)
	tool = TOOL.new()
	tool.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(tool)
	tool.setup(ship, field, artwork)
	tool.fired.connect(_on_tool_fired)
	tool.timing_changed.connect(func(reason: String): notify("CHUNK TIMING: " + reason, 4.0))
	machinery_audio = AUDIO.new()
	add_child(machinery_audio)
	machinery_audio.master_level = float(settings.audio_level)
	var canvas := CanvasLayer.new()
	canvas.name = "FlightInstrumentation"
	canvas.layer = 8
	add_child(canvas)
	hud = HUD.new()
	canvas.add_child(hud)
	_ghost_lead = GHOST_LEAD.new()
	canvas.add_child(_ghost_lead)
	_ghost_lead.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.action_requested.connect(_on_console_action)
	mouse_flight_panel = MOUSE_FLIGHT_PANEL.new()
	mouse_flight_panel.visible = false
	canvas.add_child(mouse_flight_panel)
	mouse_flight_panel.requested.connect(_mouse_panel_request)
	mouse_flight_panel.routine_start.connect(_start_panel_routine)
	_director_panel=DIRECTOR_PANEL.new()
	_director_panel.hide()
	canvas.add_child(_director_panel)
	_director_panel.requested.connect(_director_action)
	_apply_tuning()
	ship.set_flight_mode(mode)
	_update_camera(0.0)
	if DisplayServer.get_name() != "headless" and not OS.has_feature("web"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if args.has("--mouse-flight-panel"):
		_mouse_panel_set_enabled(true)
	hud.show_notice("ESDF · Shift engine · E/D throttle · Q align · X retrograde · T view lock · H help" if _is_esdf() else "Mouse aims only  ·  F align  ·  G tool  ·  R view lock  ·  RMB orbit  ·  H / F1 controls", 8.0)
	if _side_boost_enabled and _is_esdf() and not _mouse_panel_enabled:
		notify("Side boosts: hold S/F/Space/Z for direction, then tap B.", 8.0)

func get_camera() -> Camera3D:
	return camera

func get_tool() -> Node3D:
	return tool

func get_status() -> Dictionary:
	return _last_status.duplicate()

func get_effective_settings() -> Dictionary:
	# Render controls are session presentation state, not persisted flight tuning.
	var effective: Dictionary = settings.duplicate()
	var lab: Node = get_parent().get_node_or_null("RenderLab")
	if is_instance_valid(lab):
		effective["render_profile"] = lab.profile
		effective["render_scale"] = lab.scale
	return effective

func get_settings_observation() -> Dictionary:
	return hud.get_settings_observation() if is_instance_valid(hud) else {}

func set_automation_enabled(enabled: bool) -> void:
	_cut_esdf("AUTOMATION TRANSITION — RE-ENGAGE")
	automation_enabled = enabled
	main_throttle = 0.0
	_reset_steering()
	if not enabled and is_instance_valid(tool):
		tool.aim_override_enabled = false
		_sequence = maxi(_sequence, int(ship.get_telemetry().get("last_command_sequence", _sequence)) + 1)

func request_fire_at(world_position: Vector3) -> void:
	if not is_instance_valid(tool):
		return
	tool.aim_override_enabled = true
	tool.aim_override_world = world_position
	_pending_fire = true

func request_fire() -> void:
	_pending_fire = true

func notify(message: String, duration_s: float = 4.0) -> void:
	if is_instance_valid(hud):
		hud.show_notice(message, duration_s)

func set_capture_state(enabled: bool, message: String = "") -> void:
	capturing = enabled
	if not message.is_empty():
		notify(message, 5.0)

func _physics_process(delta: float) -> void:
	if _routine.active and not is_instance_valid(ship):
		_routine.stop("body_replaced")
		last_command_receipt={}
		_queue_finish("body_replaced")
	if not _initialized or not is_instance_valid(ship) or menu_open or get_tree().paused:
		return
	if _initial_target_pending:
		_initial_target_pending = false
		_select_target()
	if not automation_enabled:
		if _routine.active and (not _routine_can_run() or _routine_held_key()):
			stop_flight_routine("control_override")
		if _routine.active:
			last_command=_routine.tick(delta,ship)
			if not _routine.active:
				engine_management.cut("AUTOPILOT %s — MANUAL MAIN OFF" % _routine.reason.replace("_"," ").to_upper())
		else:
			last_command = _mouse_panel_command(delta) if _mouse_panel_enabled else _read_command(delta)
		_sequence += 1
		last_command["sequence"] = _sequence
		last_command["generation"] = ship.generation
		last_command_receipt = ship.submit_command(last_command)
		if _routine.active and not last_command_receipt.get("accepted",false):
			stop_flight_routine("command_rejected")
		if not _routine.active:
			_queue_finish(_routine.reason if last_command_receipt.get("accepted",false) else "neutral_rejected")
	var fire: bool = _pending_fire
	if not automation_enabled and _input_armed and not _mouse_panel_enabled:
		fire = fire or (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT))
		var pad: int = _controller()
		fire = fire or (pad >= 0 and Input.is_joy_button_pressed(pad, JOY_BUTTON_A))
	_pending_fire = false
	var retained_target: Variant = _alignment_target_world if _alignment_target_retained and _alignment_target_valid else null
	var target_off_view: bool = retained_target != null and not _retained_target_visible()
	var subject: Dictionary = {}
	var timing_armed: bool = tool.timing_is_armed()
	if timing_armed:
		var tether: Node = _tether()
		subject = tether.timing_subject() if is_instance_valid(tether) else {}
	tool.tick(delta, fire, camera, _aim_screen(), _freelook or target_off_view, retained_target, subject, timing_armed and _tether_panel_live())
	if _routine_lock_pending:
		_refresh_routine_reference()

func _process(delta: float) -> void:
	if not _initialized or not is_instance_valid(ship):
		return
	if _is_esdf() and not automation_enabled and DisplayServer.get_name() != "headless":
		var captured: bool = Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
		if _pointer_was_captured and not captured and not menu_open:
			_cut_esdf("POINTER RELEASED — RE-ENGAGE")
			_input_armed = false
		_pointer_was_captured = captured
	_frame_ms = lerpf(_frame_ms, delta * 1000.0, 0.12)
	if not menu_open:
		_update_camera(delta)
	_update_ghost_lead(delta)
	var telemetry: Dictionary = ship.get_telemetry()
	artwork.update_visuals(telemetry, delta if not menu_open else 0.0)
	machinery_audio.update_thrust(telemetry)
	_last_status = _make_status(telemetry)
	hud.refresh(_last_status)
	if _mouse_panel_enabled and is_instance_valid(mouse_flight_panel):
		mouse_flight_panel.update_boosts(_side_boost_enabled, _side_boost_live(true)
			and _side_boost_request_left_s <= 0.0 and float(ship.side_boost.rearm_in_s) <= 0.000001)
		var tether: Node = _tether()
		var rope: Dictionary = tether.snapshot() if is_instance_valid(tether) else {}
		mouse_flight_panel.update_status(_mouse_panel_armed, engine_management.engaged, engine_management.setpoint, _mechanical_grip_active(), rope, is_instance_valid(tether) and _tether_panel_live(), tool.timing_snapshot(), _ghost_lead_enabled)
		if mouse_flight_panel.routines.visible:
			var ref_body := _routine_selected_reference()
			var data := {"world_speed_m_s":ship.linear_velocity.length()}
			var target_label := "none"
			if ref_body!=null:
				data=FLIGHT_OBSERVATION.sample(ship.global_position,ship.linear_velocity,ref_body.global_position,ref_body.linear_velocity)
				target_label="%s · %.0f m" % [_target_name(ref_body,field.get_landmarks()),float(data.get("range_m",0.0))]
			mouse_flight_panel.routines.refresh(get_flight_routine(),target_label,data,_routine_can_run())
	_render_queue()
	if _save_due >= 0.0:
		_save_due -= delta
		if _save_due < 0.0:
			_save_settings()

func _toggle_eligible(key: int) -> bool:
	if key in [KEY_PERIOD, KEY_SLASH]:
		return true
	if key == KEY_CTRL and OS.has_feature("web") and _is_esdf() and not bool(settings.ctrl_descent):
		return false
	if key == KEY_V and not _is_esdf() and not OS.has_feature("web"):
		return false
	return key in (ESDF_HELD if _is_esdf() else LEGACY_HELD)

func hold_input(key: int) -> bool:
	if bool(settings.keyboard_toggle_hold) and _toggle_eligible(key):
		return bool(_latched_keys.get(key, false))
	return Input.is_physical_key_pressed(key)

func _input(event: InputEvent) -> void:
	if not _initialized:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var key: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		if OS.has_feature("web") or _is_esdf():
			match key:
				KEY_M: key = KEY_ESCAPE
				KEY_H: key = KEY_F1
				KEY_J: key = KEY_F3
				KEY_P: key = KEY_F9
		if key == KEY_ESCAPE:
			_set_menu(not menu_open)
			get_viewport().set_input_as_handled()
			return
		if _routine.active and key in ROUTINE_OVERRIDE_KEYS:
			stop_flight_routine("manual_override")
			get_viewport().set_input_as_handled()
			return
		if _queue_open and key in ROUTINE_OVERRIDE_KEYS:
			var input_focus := get_viewport().gui_get_focus_owner()
			if not (input_focus is LineEdit and input_focus.editable): _director.disarm("manual_override")
		if menu_open or _mouse_panel_enabled:
			return
		if key == KEY_X:
			_latched_keys.clear()
		if bool(settings.keyboard_toggle_hold) and _input_armed and not automation_enabled and not _freelook and _toggle_eligible(key):
			if _latched_keys.erase(key):
				get_viewport().set_input_as_handled()
				return
			_latched_keys[key] = true
			if key not in [KEY_E, KEY_D] or not _is_esdf():
				get_viewport().set_input_as_handled()
				return
		if _is_esdf():
			_esdf_key_press(key)
			return
		match key:
			KEY_TAB:
				_cycle_mode()
			KEY_1:
				_set_mode("manual")
			KEY_2:
				_set_mode("assisted")
			KEY_3:
				_set_mode("precision")
			KEY_X:
				main_throttle = 0.0
				_main_inhibited = true
				notify("Main cut  ·  release W / Shift or trigger before reapplying", 2.5)
			KEY_B:
				main_throttle = 0.0
			KEY_C:
				_reset_steering()
			KEY_R:
				_request_camera_recenter()
			KEY_F:
				if _input_armed and not _freelook and str(settings.alignment_activation) == "toggle":
					if _alignment_latched:
						_clear_alignment()
					else:
						_alignment_latched = true
						_alignment_target_valid = false
						_alignment_interrupted = false
						_alignment_release_required = false
			KEY_G:
				tool.cycle_mode()
				notify(str(tool.get_status().label), 2.0)
			KEY_T:
				_select_target()
			KEY_Y:
				_toggle_reference()
			KEY_F1:
				hud.help_visible = not hud.help_visible
			KEY_F3:
				hud.diagnostics_visible = not hud.diagnostics_visible
			KEY_F4:
				settings.translation_assist = not settings.translation_assist
				notify("Translation damping " + ("enabled" if settings.translation_assist else "disabled"))
				_save_due = 0.5
			KEY_F5:
				settings.rotation_assist = not settings.rotation_assist
				notify("Rotation damping " + ("enabled" if settings.rotation_assist else "disabled"))
				_save_due = 0.5
			KEY_F9:
				_toggle_capture()
			KEY_EQUAL, KEY_PLUS:
				settings.camera_distance = clampf(float(settings.camera_distance) - 1.5, 13.0, 45.0)
				_save_due = 0.5
			KEY_MINUS:
				settings.camera_distance = clampf(float(settings.camera_distance) + 1.5, 13.0, 45.0)
				_save_due = 0.5
	if event is InputEventMouseButton and not menu_open and not _mouse_panel_enabled:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			_freelook = event.pressed
			if _freelook:
				_camera_recenter_pending = false
				var alignment_was_requested: bool = _alignment_active or _alignment_latched or Input.is_physical_key_pressed(_alignment_key())
				_clear_alignment(alignment_was_requested)
			camera_controller.set_orbit_active(_freelook)
		if event.pressed:
			if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
				var step: float = 1.0 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1.0
				if bool(settings.wheel_throttle) and not _is_esdf():
					main_throttle = clampf(main_throttle + step * 0.1, 0.0, 1.0)
					if step > 0.0:
						_main_inhibited = false
				else:
					settings.camera_distance = clampf(float(settings.camera_distance) - step * 1.5, 13.0, 45.0)
					_save_due = 0.5
			elif event.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				if OS.has_feature("web"):
					_cut_esdf("POINTER CAPTURE — RE-ENGAGE")
					_input_armed = false
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and not menu_open and not automation_enabled and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		if _freelook:
			camera_controller.orbit(event.relative, float(settings.orbit_sensitivity))
		else:
			_accumulate_mouse_motion(event.relative)
	if event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_START:
			_set_menu(not menu_open)
		elif not menu_open:
			match event.button_index:
				JOY_BUTTON_B:
					tool.cycle_mode()
				JOY_BUTTON_X:
					_select_target()
				JOY_BUTTON_Y:
					_cycle_mode()

func _read_command(delta: float = 1.0 / 60.0) -> Dictionary:
	if _is_esdf() and OS.has_feature("web") and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		if engine_management.engaged:
			engine_management.cut("POINTER NOT CAPTURED — RE-ENGAGE")
		_latched_keys.clear()
		_input_armed = false
		return _esdf_safe_command()
	if not _input_armed:
		var held: bool = Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
		for key in [KEY_SHIFT, KEY_W, KEY_Z, KEY_S, KEY_A, KEY_D, KEY_SPACE, KEY_CTRL, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_Q, KEY_E, KEY_B, KEY_F, KEY_G, KEY_R, KEY_C, KEY_V, KEY_X, KEY_T]:
			held = held or Input.is_physical_key_pressed(key)
		if OS.has_feature("web"):
			held = held or Input.is_physical_key_pressed(KEY_V)
		var held_pad: int = _controller()
		if held_pad >= 0:
			for axis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y, JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]:
				held = held or absf(Input.get_joy_axis(held_pad, axis)) > float(settings.controller_deadzone)
			held = held or Input.get_joy_axis(held_pad, JOY_AXIS_TRIGGER_RIGHT) > 0.1
			for button in [JOY_BUTTON_A, JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]:
				held = held or Input.is_joy_button_pressed(held_pad, button)
		if held:
			if _is_esdf():
				return _esdf_safe_command()
			return {"translation": Vector3.ZERO, "rotation": Vector3.ZERO, "main_throttle": 0.0, "brake": false,
				"translation_assist": bool(settings.translation_assist), "rotation_assist": bool(settings.rotation_assist)}
		_input_armed = true
	if _is_esdf():
		return _read_esdf_command(delta)
	var descend: bool = hold_input(KEY_CTRL) or (OS.has_feature("web") and hold_input(KEY_V))
	var translation := Vector3(float(hold_input(KEY_D)) - float(hold_input(KEY_A)),
		float(hold_input(KEY_SPACE)) - float(descend),
		float(hold_input(KEY_S)) - float(hold_input(KEY_Z)))
	var rotation := Vector3(float(hold_input(KEY_UP)) - float(hold_input(KEY_DOWN)),
		float(hold_input(KEY_LEFT)) - float(hold_input(KEY_RIGHT)),
		0.0 if _freelook else float(hold_input(KEY_Q)) - float(hold_input(KEY_E)))
	var main_key: bool = hold_input(KEY_W) or hold_input(KEY_SHIFT)
	var throttle: float = maxf(main_throttle, 1.0 if main_key else 0.0)
	var brake: bool = Input.is_physical_key_pressed(KEY_B)
	var pad: int = _controller()
	var main_trigger: float = 0.0
	if pad >= 0:
		translation.x += _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_LEFT_X))
		translation.z += _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_LEFT_Y))
		translation.y += float(Input.is_joy_button_pressed(pad, JOY_BUTTON_RIGHT_SHOULDER)) - float(Input.is_joy_button_pressed(pad, JOY_BUTTON_LEFT_SHOULDER))
		rotation.x -= _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_Y)) * (-1.0 if bool(settings.controller_invert_y) else 1.0)
		rotation.y -= _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X))
		rotation.z += float(Input.is_joy_button_pressed(pad, JOY_BUTTON_DPAD_LEFT)) - float(Input.is_joy_button_pressed(pad, JOY_BUTTON_DPAD_RIGHT))
		main_trigger = clampf(Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_RIGHT), 0.0, 1.0)
		throttle = maxf(throttle, main_trigger)
		brake = brake or Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_LEFT) > 0.12
	# Ordinary aiming supplies no attitude command. Any manual attitude input
	# cancels a latch and requires a fresh F press, avoiding surprise re-engagement.
	var align_held: bool = Input.is_physical_key_pressed(KEY_F)
	if not align_held:
		_alignment_release_required = false
	if rotation.length_squared() > 0.000001:
		if _alignment_active or _alignment_latched or align_held:
			_clear_alignment(true)
	elif not _freelook:
		var requested_alignment: bool = _alignment_latched if str(settings.alignment_activation) == "toggle" else align_held
		if requested_alignment and not _alignment_release_required:
			_alignment_active = true
			_alignment_interrupted = false
			rotation += _alignment_rotation(brake)
		elif _alignment_active:
			_clear_alignment()
	if _main_inhibited:
		throttle = 0.0
		if not main_key and main_trigger < 0.05:
			_main_inhibited = false
	if brake:
		main_throttle = 0.0
		throttle = 0.0
		_main_inhibited = main_key or main_trigger >= 0.05
	if str(settings.translation_frame) == "camera" and is_instance_valid(camera):
		# Stable view-relative trim; no hull roll is inherited by the screen axes.
		translation = ship.global_basis.orthonormalized().transposed() * _view_frame() * translation
	return {"translation": translation.clamp(-Vector3.ONE, Vector3.ONE), "rotation": rotation.clamp(-Vector3.ONE, Vector3.ONE),
		"main_throttle": throttle, "brake": brake, "translation_assist": bool(settings.translation_assist),
		"rotation_assist": bool(settings.rotation_assist), "responsive_rotation": bool(settings.responsive_rotation)}

func _reset_steering() -> void:
	# Reset only the control intent. Physical pose and momentum remain authoritative.
	_clear_alignment()
	aim_stick = Vector2.ZERO
	_aim_revision += 1

func _clear_alignment(interrupted: bool = false) -> void:
	_release_retained_target_to_cursor()
	_alignment_latched = false
	_alignment_active = false
	_alignment_target_valid = false
	_alignment_target_retained = false
	_alignment_interrupted = interrupted
	_alignment_release_required = interrupted and Input.is_physical_key_pressed(_alignment_key())
	_alignment_status = ("INTERRUPTED / PRESS Q AGAIN" if _is_esdf() else "INTERRUPTED / PRESS F AGAIN") if interrupted else "INACTIVE"

func _release_retained_target_to_cursor() -> void:
	# Preserve the visible aim when deliberate alignment or locking ends.
	if _alignment_target_retained and _alignment_target_valid and _retained_target_visible():
		var view: Vector2 = get_viewport().get_visible_rect().size
		var projected: Vector2 = camera.unproject_position(_alignment_target_world)
		aim_stick = ((projected - view * 0.5) / (view * 0.5)).clamp(Vector2(-0.92, -0.92), Vector2(0.92, 0.92))

func _accumulate_mouse_motion(relative: Vector2) -> void:
	if relative.length_squared() <= 0.0:
		return
	# In locked alignment the reticle follows the world anchor. Deliberate mouse
	# movement starts at that visible reticle, then requests a fresh physical ray.
	_release_retained_target_to_cursor()
	var invert: float = -1.0 if bool(settings.invert_y) else 1.0
	var view: Vector2 = get_viewport().get_visible_rect().size
	var half_view := Vector2(maxf(view.x * 0.5, 1.0), maxf(view.y * 0.5, 1.0))
	var motion := Vector2(relative.x, relative.y * invert)
	aim_stick = (aim_stick + motion * float(settings.mouse_sensitivity) / half_view).clamp(Vector2(-0.92, -0.92), Vector2(0.92, 0.92))
	_aim_revision += 1

func _capture_alignment_target() -> void:
	var screen: Vector2 = _cursor_screen()
	var from: Vector3 = camera.project_ray_origin(screen)
	var to: Vector3 = from + camera.project_ray_normal(screen) * float(tool.MODES[tool.mode].range_m)
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [ship.get_rid()]
	query.hit_from_inside = false
	var hit: Dictionary = ship.get_world_3d().direct_space_state.intersect_ray(query)
	_alignment_target_world = hit.get("position", to)
	_alignment_target_valid = true
	_alignment_target_revision = _aim_revision

func _alignment_rotation(brake_requested: bool = false) -> Vector3:
	var retain: bool = camera_controller != null and camera_controller.is_lock_requested()
	if not retain or not _alignment_target_retained or not _alignment_target_valid or _alignment_target_revision != _aim_revision:
		_capture_alignment_target()
	_alignment_target_retained = retain
	var frame: Basis = ship.global_basis.orthonormalized()
	var forward: Vector3 = -frame.z
	_alignment_direction = (_alignment_target_world - ship.global_position).normalized()
	if _alignment_direction.length_squared() < 0.5:
		_alignment_status = "UNAVAILABLE / TARGET TOO CLOSE"
		return Vector3.ZERO
	_alignment_error = forward.angle_to(_alignment_direction)
	_alignment_status = "ALIGNED" if _alignment_error < deg_to_rad(1.0) and ship.angular_velocity.length() < 0.05 else "ACQUIRING"
	if retain and not _retained_target_visible():
		_alignment_status = "ACTIVE / TARGET OFF VIEW"
	var axis: Vector3 = forward.cross(_alignment_direction)
	if axis.length_squared() < 0.00000001:
		# Resolve the antipode in hull coordinates, never a privileged world up.
		axis = frame.y
	var local_axis: Vector3 = frame.transposed() * axis.normalized()
	if (mode == "manual" or not bool(settings.rotation_assist)) and not brake_requested:
		# In manual mode the normalized command requests torque, not angular rate.
		# Explicit alignment must therefore supply its own damping through the same
		# finite RCS. The manual coast contract resumes immediately on F release.
		var profile: Dictionary = ship.propulsion.profile
		var acceleration: Vector3 = profile.angular_acceleration_rad_s2
		if bool(settings.responsive_rotation):
			acceleration = (profile.brake_angular_acceleration_rad_s2 as Vector3) * 0.55
		if mode == "precision":
			acceleration *= float(ship.propulsion.tuning.precision_scale)
		var local_rate: Vector3 = frame.transposed() * ship.angular_velocity
		var proportional: Vector3 = Vector3(local_axis.x, local_axis.y, 0.0) * _alignment_error * 4.0
		var result := Vector3.ZERO
		for component in range(2):
			# Critical small-angle damping: alpha=a*(4*error-d*omega).
			var damping: float = 4.0 / sqrt(maxf(acceleration[component], 0.0001))
			result[component] = clampf(proportional[component] - damping * local_rate[component], -1.0, 1.0)
		return result
	if _alignment_error < 0.003:
		return Vector3.ZERO
	return Vector3(local_axis.x, local_axis.y, 0.0) * minf(1.0, _alignment_error * 4.0)

func get_alignment_observation() -> Dictionary:
	return {"active": _alignment_active, "latched": _alignment_latched,
		"status": _alignment_status, "activation_policy": str(settings.alignment_activation),
		"target_world": _alignment_target_world, "target_valid": _alignment_target_valid,
		"requested_direction": _alignment_direction, "error_rad": _alignment_error,
		"target_retained": _alignment_target_retained, "manual_interrupted": _alignment_interrupted,
		"release_required": _alignment_release_required, "aim_revision": _aim_revision,
		"target_revision": _alignment_target_revision,
		"target_visible": _retained_target_visible() if _alignment_target_valid else false}

func _view_frame() -> Basis:
	return camera_controller.basis() if camera_controller != null else _camera_reference_basis

func _request_camera_recenter() -> void:
	# Compatibility method name retained for native callers. R now explicitly
	# toggles full attitude lock; there is no passive heading-follow mode.
	if camera_controller == null:
		return
	_release_retained_target_to_cursor()
	var was_locked: bool = camera_controller.is_lock_requested()
	camera_controller.toggle_lock()
	settings.follow_hull = camera_controller.is_lock_requested()
	if was_locked:
		_alignment_target_retained = false
		_alignment_target_valid = false
	elif _alignment_active:
		_capture_alignment_target()
		_alignment_target_retained = true
	notify("Hull lock requested" if camera_controller.is_lock_requested() else "Free view selected", 2.0)

func _cursor_screen() -> Vector2:
	var view: Vector2 = get_viewport().get_visible_rect().size
	return view * 0.5 + aim_stick * view * 0.5

func _retained_target_visible() -> bool:
	if not is_instance_valid(camera) or not _alignment_target_valid or camera.is_position_behind(_alignment_target_world):
		return false
	return get_viewport().get_visible_rect().has_point(camera.unproject_position(_alignment_target_world))

func _pad_axis(value: float) -> float:
	var deadzone: float = float(settings.controller_deadzone)
	return signf(value) * pow(maxf(0.0, (absf(value) - deadzone) / (1.0 - deadzone)), float(settings.controller_curve))

func _controller() -> int:
	var pads: Array[int] = Input.get_connected_joypads()
	return pads[0] if not pads.is_empty() else -1

func _aim_screen() -> Vector2:
	if _alignment_target_retained and _alignment_target_valid and _alignment_target_revision == _aim_revision and _retained_target_visible():
		return camera.unproject_position(_alignment_target_world)
	return _cursor_screen()

func _update_camera(delta: float) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(ship) or camera_controller == null:
		return
	var spin: float = ship.angular_velocity.length()
	if spin > 1.1:
		_recovery_camera = true
	elif spin < 0.3:
		_recovery_camera = false
	var camera_roll: float = 0.0
	if _freelook and _input_armed:
		camera_roll = float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_R)) if _is_esdf() else float(Input.is_physical_key_pressed(KEY_Q)) - float(Input.is_physical_key_pressed(KEY_E))
	camera_controller.step(delta, settings, camera_roll)
	_camera_reference_basis = camera_controller.basis()
	var observation: Dictionary = camera_controller.get_observation()
	_camera_blocked = bool(observation.get("blocked", false))
	_camera_arm_length = float(observation.get("separation", settings.camera_distance))
	_camera_recenter_pending = camera_controller.status_label() == "ACQUIRING LOCK"
	settings.follow_hull = camera_controller.is_lock_requested()
	_camera_initialized = true

func _make_status(telemetry: Dictionary) -> Dictionary:
	var result: Dictionary = {"propulsion_management": get_propulsion_observation(), "telemetry": telemetry, "tool": tool.get_status(), "settings": get_effective_settings(),
		"mode": mode, "speed_m_s": ship.linear_velocity.length(), "main_throttle": float(telemetry.get("main_throttle", 0.0)),
		"main_output": float(telemetry.get("main_output", 0.0)), "braking": bool(telemetry.get("brake", false)),
		"frame_ms": _frame_ms, "capturing": capturing, "freelook": _freelook, "camera_blocked": _camera_blocked,
		"recovery_camera": _recovery_camera, "alignment": get_alignment_observation(),
		"camera_state": camera_controller.get_observation(), "camera_label": camera_controller.status_label(),
		"retained_target_off_view": _alignment_target_retained and not _retained_target_visible(),
		"aim_screen": _aim_screen(), "world": field.get_stats(), "reference_assist": reference_assist,
		"automation_enabled": automation_enabled, "menu_open": menu_open, "input_sequence": _sequence,
		"input_armed": _input_armed}
	if bool(settings.flight_vector_readout):
		var hull: Basis = ship.global_basis.orthonormalized()
		result["flight_vector_readout"] = {
			"position_m": ship.global_position,
			"velocity_m_s": ship.linear_velocity,
			"forward": -hull.z,
			"up": hull.y,
		}
	var tool_point: Vector3 = tool.aim_point_world
	result["tool_point_visible"] = not camera.is_position_behind(tool_point)
	if result.tool_point_visible:
		result["tool_screen"] = camera.unproject_position(tool_point)
	var hull_point: Vector3 = camera.global_position - ship.global_basis.orthonormalized().z * 500.0
	if not camera.is_position_behind(hull_point):
		result["heading_screen"] = camera.unproject_position(hull_point)
	else:
		result["hull_off_view"] = true
	var view: Vector2 = get_viewport().get_visible_rect().size
	var local_velocity: Vector3 = camera.global_basis.inverse() * ship.linear_velocity
	var speed: float = ship.linear_velocity.length()
	if speed > 0.1:
		var velocity_point: Vector3 = camera.global_position + ship.linear_velocity.normalized() * 500.0
		var in_front: bool = not camera.is_position_behind(velocity_point)
		var screen := Vector2.ZERO
		if in_front:
			screen = camera.unproject_position(velocity_point)
		result["velocity_visible"] = in_front and Rect2(Vector2(45, 145), view - Vector2(90, 405)).has_point(screen)
		result["velocity_screen"] = screen
		var edge: Vector2 = Vector2(local_velocity.x, -local_velocity.y)
		if edge.length_squared() < 0.01:
			edge = Vector2.DOWN
		result["velocity_edge_direction"] = edge.normalized()
	var markers: Array[Dictionary] = []
	var landmarks: Array = field.get_landmarks()
	for landmark in landmarks:
		var position_world: Vector3 = landmark.position
		var body: Object = landmark.get("body")
		if is_instance_valid(body) and body is Node3D:
			position_world = body.global_position
		if not camera.is_position_behind(position_world) and bool(settings.landmark_markers):
			markers.append({"name": landmark.name, "screen": camera.unproject_position(position_world),
				"distance": ship.global_position.distance_to(position_world), "selected": body == selected_target})
	result["landmark_screens"] = markers
	result["has_target"] = is_instance_valid(selected_target)
	if is_instance_valid(selected_target):
		var target_point: Vector3 = selected_target.global_position
		var target_velocity: Vector3 = selected_target.linear_velocity
		var range_label: String = "OBJECT CENTRE"
		if not tool.current_hit.is_empty() and tool.current_hit.get("collider") == selected_target:
			target_point = tool.current_hit.position
			range_label = "AIMED SURFACE"
			if selected_target.has_method("velocity_at_world"):
				target_velocity = selected_target.velocity_at_world(target_point)
		var delta: Vector3 = target_point - ship.global_position
		var relative_velocity: Vector3 = ship.linear_velocity - target_velocity
		result["target_name"] = _target_name(selected_target, landmarks)
		result["target_distance_m"] = delta.length()
		result["closing_speed_m_s"] = relative_velocity.dot(delta.normalized())
		result["target_range_label"] = range_label
	else:
		reference_assist = false
	return result

func _target_name(body: RigidBody3D, landmarks: Array) -> String:
	for landmark in landmarks:
		if landmark.get("body") == body:
			return str(landmark.name)
	if body.has_meta("asteroid_id"):
		return str(body.get_meta("asteroid_id"))
	return body.name

func _select_target() -> void:
	var next: RigidBody3D
	if is_instance_valid(tool) and not tool.current_hit.is_empty():
		var hit_body: Object = tool.current_hit.get("collider")
		if is_instance_valid(hit_body) and hit_body is RigidBody3D:
			next = hit_body
	if next == null:
		var score: float = INF
		var forward: Vector3 = -ship.global_basis.z
		for landmark in field.get_landmarks():
			var candidate: Object = landmark.get("body")
			if not is_instance_valid(candidate) or not candidate is RigidBody3D:
				continue
			var offset: Vector3 = candidate.global_position - ship.global_position
			var angle: float = forward.angle_to(offset.normalized())
			var candidate_score: float = angle * 800.0 + offset.length()
			if angle < PI * 0.55 and candidate_score < score:
				next = candidate
				score = candidate_score
	selected_target = next
	if reference_assist:
		if is_instance_valid(selected_target):
			ship.set_reference_body(selected_target)
		else:
			ship.clear_reference_body()
	if is_instance_valid(next):
		notify("Reference: " + _target_name(next, field.get_landmarks()), 2.5)

func _toggle_reference() -> void:
	if not is_instance_valid(selected_target):
		_select_target()
	if not is_instance_valid(selected_target):
		notify("Aim at an asteroid and choose a reference in the Flight Console" if _is_esdf() else "Aim at an asteroid and press T to choose a reference")
		return
	reference_assist = not reference_assist
	if reference_assist:
		ship.set_reference_body(selected_target)
	else:
		ship.clear_reference_body()
	notify("Target-relative damping " + ("enabled" if reference_assist else "disabled"))

func _cycle_mode() -> void:
	var modes: Array[String] = ["manual", "assisted", "precision"]
	if _is_esdf():
		modes.append("acro")
	_set_mode(modes[(modes.find(mode) + 1) % modes.size()])

func _set_mode(next_mode: String) -> void:
	if not ["manual", "assisted", "precision", "acro"].has(next_mode):
		return
	if next_mode != mode:
		_latched_keys.clear()
	mode = next_mode
	if _is_esdf():
		settings.translation_assist = mode in ["assisted", "precision"]
		settings.rotation_assist = mode != "manual"
	ship.set_flight_mode(mode)
	notify(mode.to_upper() + " FLIGHT", 2.5)

func _set_menu(open: bool) -> void:
	if open:
		_mouse_panel_stop("PAUSED — RE-ARM")
		_cut_esdf("PAUSED — RE-ENGAGE")
	menu_open = open
	get_tree().paused = open
	hud.set_menu_open(open)
	if is_instance_valid(mouse_flight_panel):
		mouse_flight_panel.visible = _mouse_panel_enabled and not open
	_render_queue()
	machinery_audio.stream_paused = open
	_freelook = false
	camera_controller.clear_transient_input()
	_reset_steering()
	if open:
		_input_armed = false
		_pending_fire = false
		if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
			# This particular pointer release is a consequence of an already
			# admitted menu pause, not a second independent focus-loss event.
			var bridge: Object = Engine.get_singleton("JavaScriptBridge")
			bridge.call("eval", "window.astromechaPrepareMenuRelease && window.astromechaPrepareMenuRelease()")
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		if _mouse_panel_enabled:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		elif DisplayServer.get_name() != "headless" and not OS.has_feature("web"):
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif OS.has_feature("web"):
			notify("Click the flight canvas to recapture the pointer.", 4.0)
		_save_settings()

func _toggle_capture() -> void:
	# Root owns capture admission and I/O outcome. Its set_capture_state callback
	# reports actual recording, saved or failed state; a click proves none of them.
	capture_requested.emit(not capturing)

func _on_console_action(action: String, value: Variant) -> void:
	match action:
		"mouse_flight_panel":
			_mouse_panel_set_enabled(true)
			if _mouse_panel_enabled:
				_set_menu(false)
			else:
				notify("Select the ESDF control preset to use the mouse panel.")
		"resume":
			_set_menu(false)
		"mode":
			_set_mode(str(value))
		"control_preset":
			_set_control_preset(str(value))
		"keyboard_toggle_hold":
			_latched_keys.clear()
			settings.keyboard_toggle_hold = bool(value)
			_input_armed = false
			_save_due = 0.4
		"tool_mode":
			tool.cycle_mode()
			notify(str(tool.get_status().label), 2.0)
		"select_target":
			_select_target()
		"reference":
			_toggle_reference()
		"center_aim":
			_reset_steering()
		"profile":
			_set_menu(false)
			profile_requested.emit(str(value))
		"recover_craft":
			var current_profile: String = str(ship.get_telemetry().get("profile_id", "industrial"))
			_set_menu(false)
			profile_requested.emit(current_profile)
		"arm_laboratory":
			_set_menu(false)
			arm_laboratory_requested.emit(str(value))
		"density":
			_set_menu(false)
			reset_requested.emit(str(value))
		"capture":
			_toggle_capture()
		"open_captures":
			if OS.has_feature("web"):
				notify("Use the JSON and CSV download links in the browser toolbar after stopping a capture.", 6.0)
				return
			var directory: String = ProjectSettings.globalize_path("user://captures")
			DirAccess.make_dir_recursive_absolute(directory)
			var result: Error = OS.shell_open(directory)
			if result != OK:
				notify("Captures: " + directory, 6.0)
		"quit":
			if capturing:
				capturing = false
				capture_requested.emit(false)
			_save_settings()
			get_tree().paused = false
			get_tree().quit()
		"diagnostics":
			hud.diagnostics_visible = not hud.diagnostics_visible
		"camera_lock":
			_request_camera_recenter()
		"render_profile", "render_scale":
			var lab: Node = get_parent().get_node_or_null("RenderLab")
			if is_instance_valid(lab):
				if action == "render_profile":
					lab.apply_profile(str(value))
				else:
					lab.apply_profile(lab.profile, float(value))
		"defaults":
			_cut_esdf("DEFAULTS — RE-ENGAGE")
			var previous_preset: String = str(settings.control_preset)
			_clear_alignment()
			if camera_controller.is_lock_requested():
				camera_controller.toggle_lock()
			_view_launch_originals.clear()
			settings = DEFAULTS.duplicate(true)
			settings.control_preset = previous_preset
			settings.translation_frame = "hull" if _is_esdf() else "camera"
			settings.translation_assist = not _is_esdf() or mode in ["assisted", "precision"]
			_apply_tuning()
			hud.state.settings = get_effective_settings()
			hud.set_menu_open(true)
			_save_settings()
		_:
			if DEFAULTS.has(action):
				_view_launch_originals.erase(action)
				settings[action] = value
				if action == "alignment_activation":
					_clear_alignment()
				if action in ["camera_follow", "camera_omega", "camera_damping", "camera_max_displacement"]:
					camera_controller.reset_follow()
				_apply_tuning()
				_save_due = 0.4

func _apply_tuning() -> void:
	_side_boost_enabled = bool(settings.side_boost_enabled)
	if not _side_boost_enabled:
		_cancel_side_boost()
	if is_instance_valid(ship):
		ship.set_tuning({"assist_strength": float(settings.assist_strength), "precision_scale": float(settings.precision_scale)})
	if is_instance_valid(machinery_audio):
		machinery_audio.master_level = float(settings.audio_level)
	if is_instance_valid(ship) and ship.get_world_3d().environment != null:
		var environment: Environment = ship.get_world_3d().environment
		environment.background_mode = Environment.BG_SKY if bool(settings.starfield) else Environment.BG_COLOR

func _on_tool_fired(receipt: Dictionary) -> void:
	machinery_audio.trigger_shot(tool.mode == "impact")
	tool_fired.emit(receipt)
	var reason: String = str(receipt.get("reason", ""))
	if reason.contains("capacity") or reason.contains("limit"):
		notify("Fragment capacity reached; existing physical material is retained", 5.0)
	elif int(receipt.get("detached_count", 0)) > 0:
		var action: String = "REWORKED" if float(receipt.get("reworked_mass_kg", 0.0)) > 0.0 else "DETACHED"
		notify(action + "  %.1f t  /  %d physical chunks" % [float(receipt.get("detached_mass_kg", 0.0)) / 1000.0, int(receipt.detached_count)], 2.0)

func _settings_path() -> String:
	# Version the Web controls schema independently from native user settings.
	return "user://astromecha_controls-esdf-001-web.cfg" if OS.has_feature("web") else "user://astromecha_controls-esdf-001.cfg"

func _load_settings() -> void:
	var config := ConfigFile.new()
	if config.load(_settings_path()) != OK:
		return
	for key in DEFAULTS:
		var value: Variant = config.get_value("flight", key, DEFAULTS[key])
		if typeof(value) == typeof(DEFAULTS[key]) or (DEFAULTS[key] is float and value is int):
			settings[key] = value
	if int(config.get_value("flight", "controls_revision", 1)) < 3:
		# Existing installs must not restore the rejected coupled view or moving sky.
		settings.translation_frame = "camera"
		settings.follow_hull = false
		settings.starfield = false
		settings.mouse_sensitivity = 1.0
		settings.invert_y = false
	settings.follow_hull = false # Lock activation is deliberately never restored.
	if str(settings.control_preset) not in ["esdf", "legacy"]:
		settings.control_preset = "esdf"
	if str(settings.rotation_frame) not in ["hull", "camera"]:
		settings.rotation_frame = "hull"
	if not str(settings.alignment_activation) in ["hold", "toggle"]:
		settings.alignment_activation = "hold"
	if not str(settings.camera_follow) in ["rigid", "radial", "elastic_3d", "cinematic"]:
		settings.camera_follow = "rigid"
	settings.camera_omega = clampf(float(settings.camera_omega), 1.0, 10.0)
	settings.camera_damping = clampf(float(settings.camera_damping), 0.5, 2.0)
	settings.camera_max_displacement = clampf(float(settings.camera_max_displacement), 0.0, 8.0)
	settings.camera_distance = clampf(float(settings.camera_distance), 13.0, 45.0)
	settings.mouse_sensitivity = clampf(float(settings.mouse_sensitivity), 0.2, 2.5)
	settings.controller_deadzone = clampf(float(settings.controller_deadzone), 0.05, 0.35)
	settings.controller_curve = clampf(float(settings.controller_curve), 1.0, 2.5)
	settings.orbit_sensitivity = clampf(float(settings.orbit_sensitivity), 0.3, 2.5)
	settings.audio_level = clampf(float(settings.audio_level), 0.0, 1.0)

func _save_settings() -> void:
	var config := ConfigFile.new()
	for key in settings:
		config.set_value("flight", key, _view_launch_originals.get(key, settings[key]))
	config.set_value("flight", "controls_revision", 5)
	config.save(_settings_path())

func _exit_tree() -> void:
	if menu_open and is_inside_tree():
		get_tree().paused = false
	if is_instance_valid(artwork):
		artwork.queue_free()

# ESDF experimental pilot layer. All returned vectors are commands, not poses.
func _is_esdf() -> bool:
	return str(settings.get("control_preset", "esdf")) == "esdf"

func _alignment_key() -> int:
	return KEY_Q if _is_esdf() else KEY_F

func _esdf_safe_command() -> Dictionary:
	return {"translation": Vector3.ZERO, "rotation": Vector3.ZERO,
		"main_throttle": 0.0, "brake": false, "constrained_propulsion": true,
		"translation_assist": false, "rotation_assist": false,
		"responsive_rotation": bool(settings.responsive_rotation)}

func _cut_esdf(reason: String) -> void:
	_latched_keys.clear()
	if is_instance_valid(_ghost_lead):
		_ghost_lead.reset()

	if is_instance_valid(tool):
		tool.cancel_timing("SAFE")
	var tether: Node = _tether()
	if is_instance_valid(tether):
		tether.clear_panel_controls()
	_cancel_side_boost()
	_director.disarm(reason.to_lower())
	if _routine.active:
		_routine.stop("manual_stop" if reason.begins_with("DIRECTOR STOP") else ("cancelled" if reason.begins_with("AUTOPILOT CANCELLED") else "safety_cut"))
	engine_management.cut(reason)
	_retro_ready = false
	if not _is_esdf() or automation_enabled or not is_instance_valid(ship):
		return
	last_command = _esdf_safe_command()
	_sequence = maxi(_sequence, int(ship.last_sequence)) + 1
	last_command["sequence"] = _sequence
	last_command["generation"] = ship.generation
	last_command_receipt = ship.submit_command(last_command)
	_queue_finish(_routine.reason if last_command_receipt.get("accepted",false) else "neutral_rejected")

func _set_control_preset(next_preset: String) -> void:
	if next_preset not in ["legacy", "esdf"] or next_preset == str(settings.control_preset):
		return
	if _mouse_panel_enabled and next_preset != "esdf":
		_mouse_panel_stop("PRESET CHANGED — RE-ARM")
		_mouse_panel_enabled = false
		mouse_flight_panel.hide()
	_cut_esdf("PRESET CHANGED — RE-ENGAGE")
	main_throttle = 0.0
	_main_inhibited = true
	_input_armed = false
	_reset_steering()
	_retro_held = false
	_retro_blocked = false
	_retro_status = "INACTIVE"
	settings.control_preset = next_preset
	settings.translation_frame = "hull" if _is_esdf() else "camera"
	settings.rotation_frame = "hull"
	_set_mode("acro" if _is_esdf() else "assisted")
	if not _is_esdf():
		settings.translation_assist = true
		settings.rotation_assist = true
	if is_instance_valid(hud):
		hud.state.settings = get_effective_settings()
		hud.state.mode = mode
		hud.set_menu_open(menu_open)
	_save_due = 0.4

func _cancel_side_boost() -> void:
	_side_boost_request = Vector3.ZERO
	_side_boost_request_left_s = 0.0

func _side_boost_live(panel: bool = false) -> bool:
	if not (_side_boost_enabled and _is_esdf() and not menu_open and not automation_enabled
			and not _routine.active and is_instance_valid(ship) and mode != "precision"
			and not _mechanical_grip_active()
			and (DisplayServer.get_name() == "headless" or get_window().has_focus())):
		return false
	if panel:
		return (_mouse_panel_live() and _mouse_panel_armed and ship.generation == _mouse_panel_generation
			and not mouse_flight_panel.routines.visible)
	return (_input_armed and not _mouse_panel_enabled and not Input.is_physical_key_pressed(KEY_X)
		and (not OS.has_feature("web") or Input.mouse_mode == Input.MOUSE_MODE_CAPTURED))

func _side_boost_press() -> void:
	if not _side_boost_live():
		return
	var num_directions: int = (int(Input.is_physical_key_pressed(KEY_S)) + int(Input.is_physical_key_pressed(KEY_F))
		+ int(Input.is_physical_key_pressed(KEY_SPACE)) + int(Input.is_physical_key_pressed(KEY_Z)))
	if num_directions != 1:
		notify("Hold exactly one direction (S / F / Space / Z) and tap B.", 2.0)
		return
	var direction := Vector3(int(Input.is_physical_key_pressed(KEY_F)) - int(Input.is_physical_key_pressed(KEY_S)),
		int(Input.is_physical_key_pressed(KEY_SPACE)) - int(Input.is_physical_key_pressed(KEY_Z)), 0)
	_request_side_boost(direction)

func _request_side_boost(direction: Vector3) -> void:
	var rearm_in_s: float = float(ship.side_boost.rearm_in_s)
	if _side_boost_request_left_s > 0.0 or rearm_in_s > 0.000001:
		notify("Side boost recharging (%.1f s)" % rearm_in_s, 1.0)
		return
	_side_boost_request = direction
	_side_boost_request_left_s = SIDE_BOOST.DURATION_S
	notify("SIDE BOOST", 0.75)

func _esdf_key_press(key: int) -> void:
	match key:
		KEY_SHIFT:
			if _input_armed:
				if _mechanical_grip_active():
					engine_management.cut("GRIP ACTIVE — RELEASE THEN RE-ENGAGE")
					notify("Main engine inhibited while gripping; release O, then deliberately re-engage Shift")
				else:
					engine_management.toggle(Input.is_physical_key_pressed(KEY_X), _retro_ready and not _retro_blocked)
		KEY_E, KEY_D:
			if _input_armed:
				engine_management.tap_adjust(1 if key == KEY_E else -1)
		KEY_Q:
			if _input_armed and not _freelook and not Input.is_physical_key_pressed(KEY_X) and str(settings.alignment_activation) == "toggle":
				if _alignment_latched:
					_clear_alignment()
				else:
					_alignment_latched = true
					_alignment_target_valid = false
					_alignment_interrupted = false
					_alignment_release_required = false
		KEY_B:
			_side_boost_press()
		KEY_T:
			_request_camera_recenter()
		KEY_TAB:
			_cycle_mode()
		KEY_BACKSPACE:
			_reset_steering()
		KEY_F1:
			hud.help_visible = not hud.help_visible
		KEY_F3:
			hud.diagnostics_visible = not hud.diagnostics_visible
		KEY_F9:
			_toggle_capture()
		_:
			pass

func _read_esdf_command(delta: float, panel: bool = false, panel_t: Vector3 = Vector3.ZERO,
		panel_r: Vector3 = Vector3.ZERO, panel_align: bool = false) -> Dictionary:
	engine_management.hold_adjust(0 if panel else int(hold_input(KEY_E)) - int(hold_input(KEY_D)), delta)
	var mechanically_constrained: bool = _mechanical_grip_active()
	if mechanically_constrained and engine_management.engaged:
		engine_management.cut("GRIP ACTIVE — RELEASE THEN RE-ENGAGE")
		notify("Grip established; main engine inhibited, existing spool decays physically")
	var descend: bool = hold_input(KEY_Z) or ((not OS.has_feature("web") or bool(settings.ctrl_descent)) and hold_input(KEY_CTRL))
	var translation := Vector3(float(hold_input(KEY_F)) - float(hold_input(KEY_S)),
		float(hold_input(KEY_SPACE)) - float(descend), 0.0)
	var rotation := Vector3(float(hold_input(KEY_V)) - float(hold_input(KEY_C)),
		float(hold_input(KEY_A)) - float(hold_input(KEY_G)),
		0.0 if _freelook else float(hold_input(KEY_W)) - float(hold_input(KEY_R)))
	if panel:
		translation = panel_t
		rotation = panel_r
	var frame: Basis = ship.global_basis.orthonormalized()
	if str(settings.translation_frame) == "camera":
		translation = frame.transposed() * _view_frame() * translation
		translation.z = 0.0
	if str(settings.rotation_frame) == "camera":
		rotation = frame.transposed() * _view_frame() * rotation
	var manual_attitude: bool = rotation.length_squared() > 0.000001
	var held: bool = not panel and Input.is_physical_key_pressed(KEY_X)
	var rate_override: bool = false
	if mechanically_constrained:
		# The arm/grip owns mechanical motion. Passive velocity/rate assistance
		# and retained alignment must not oppose a legitimate swing or pull.
		# Explicit manual RCS inputs remain available with their finite authority.
		if _alignment_active or _alignment_latched:
			_clear_alignment(true)
		_retro_held = held
		_retro_ready = false
		_retro_blocked = held
		_retro_status = "GRIP ACTIVE — RELEASE BEFORE RETROGRADE" if held else "INACTIVE"
	elif held:
		if not _retro_held:
			_retro_blocked = false
			if engine_management.engaged:
				engine_management.cut("RETROGRADE — ALIGN THEN RE-ENGAGE")
			if _alignment_active or _alignment_latched:
				_clear_alignment(true)
		_retro_held = true
		if manual_attitude:
			_retro_blocked = true
			_retro_ready = false
			_retro_status = "MANUAL INTERVENTION — RELEASE X"
			if engine_management.engaged:
				engine_management.cut("RETROGRADE INTERRUPTED — RE-ENGAGE")
		elif not _retro_blocked:
			rotation = _retrograde_rotation(frame)
			rate_override = not _retro_blocked
		else:
			_retro_ready = false
	else:
		if _retro_held and engine_management.retrograde_burn:
			engine_management.cut("RETROGRADE RELEASED — RE-ENGAGE")
		_retro_held = false
		_retro_blocked = false
		_retro_ready = false
		_retro_status = "INACTIVE"
		var align_held: bool = panel_align if panel else Input.is_physical_key_pressed(KEY_Q)
		if not align_held:
			_alignment_release_required = false
		if manual_attitude:
			if _alignment_active or _alignment_latched or align_held:
				_clear_alignment(true)
		elif not _freelook:
			var requested: bool = panel_align if panel else (_alignment_latched if str(settings.alignment_activation) == "toggle" else align_held)
			if requested and not _alignment_release_required:
				_alignment_active = true
				_alignment_interrupted = false
				rotation += _alignment_rotation(false)
			elif _alignment_active:
				_clear_alignment()
	if not _side_boost_live(panel):
		_cancel_side_boost()
	var boost_demand := Vector3.ZERO
	if _side_boost_request_left_s > 0.0:
		boost_demand = _side_boost_request
		_side_boost_request_left_s = maxf(_side_boost_request_left_s - delta, 0.0)
	return {"translation": translation.clamp(-Vector3.ONE, Vector3.ONE), "side_boost": boost_demand,
		"rotation": rotation.clamp(-Vector3.ONE, Vector3.ONE), "main_throttle": float(engine_management.effective()),
		"brake": false, "constrained_propulsion": true, "rotation_rate_override": rate_override,
		"translation_assist": bool(settings.translation_assist) and not mechanically_constrained,
		"rotation_assist": bool(settings.rotation_assist) and not mechanically_constrained,
		"responsive_rotation": bool(settings.responsive_rotation)}

func _mechanical_grip_active() -> bool:
	var controls: Node = get_parent().get_node_or_null("ArmControls")
	if not is_instance_valid(controls):
		return false
	for grip: Node in controls.grips:
		if is_instance_valid(grip) and bool(grip.active):
			return true
	return false

func _retrograde_rotation(frame: Basis) -> Vector3:
	# World-space velocity is authoritative for this explicit burn policy.
	# Stop acquiring below a deadband, and retain the inhibit until X is released.
	var velocity: Vector3 = ship.linear_velocity
	var speed: float = velocity.length()
	var profile: Dictionary = ship.propulsion.profile
	var spool: float = float(ship.propulsion.last_result.get("main_spool_fraction", 0.0))
	_retro_cutoff_speed = maxf(0.18, spool * float(profile.main_force_n) / ship.mass * float(profile.main_spool_down_s) + 0.12)
	var minimum_speed: float = _retro_cutoff_speed if engine_management.retrograde_burn else 0.5
	if speed <= minimum_speed:
		_retro_ready = false
		_retro_blocked = true
		_retro_status = "LOW SPEED — RELEASE X"
		if engine_management.engaged:
			engine_management.cut("LOW SPEED CUTOFF — RE-ENGAGE")
		return Vector3.ZERO
	_retro_direction = -velocity / speed
	var forward: Vector3 = -frame.z
	_retro_error = forward.angle_to(_retro_direction)
	_retro_ready = _retro_error <= deg_to_rad(12.0) and ship.angular_velocity.length() <= 0.18
	_retro_status = "READY — SHIFT TO BURN" if _retro_ready else "ACQUIRING"
	if engine_management.retrograde_burn:
		if _retro_error > deg_to_rad(18.0) or ship.angular_velocity.length() > 0.3:
			engine_management.cut("RETROGRADE ALIGNMENT LOST — RE-ENGAGE")
		else:
			_retro_status = "RETROGRADE BURN"
	if _retro_error < 0.003:
		return Vector3.ZERO
	var axis: Vector3 = forward.cross(_retro_direction)
	if axis.length_squared() < 0.00000001:
		axis = frame.y # deterministic local antipode, not global up
	var local_axis: Vector3 = frame.transposed() * axis.normalized()
	return Vector3(local_axis.x, local_axis.y, 0.0) * minf(1.0, _retro_error * 2.2)

func get_propulsion_observation() -> Dictionary:
	var result: Dictionary = engine_management.observation()
	result["preset"] = str(settings.control_preset)
	result["mechanically_constrained"] = _mechanical_grip_active()
	result["assistance_policy"] = "manual_finite_rcs_only_while_gripped" if _mechanical_grip_active() else "selected_flight_mode"
	if not is_instance_valid(ship):
		return result
	var last: Dictionary = ship.propulsion.last_result
	result["actual_output"] = float(last.get("main_output", 0.0))
	if not _is_esdf():
		return result
	result["spool_fraction"] = float(last.get("main_spool_fraction", 0.0))
	result["commanded_rcs_force_n"] = last.get("commanded_rcs_force_n", Vector3.ZERO)
	result["delivered_rcs_force_n"] = last.get("delivered_rcs_force_n", Vector3.ZERO)
	result["retrograde"] = {"held": _retro_held, "ready": _retro_ready, "blocked": _retro_blocked,
		"status": _retro_status, "direction": _retro_direction, "error_rad": _retro_error,
		"cutoff_speed_m_s": _retro_cutoff_speed, "reference": "world"}
	var speed: float = ship.linear_velocity.length()
	var main_capacity: float = 0.0
	var delivered_main: float = 0.0
	for nozzle in ship.propulsion.thrusters:
		if str(nozzle.group) == "main":
			main_capacity += float(nozzle.max_force_n) * float(nozzle.health)
	for report in last.get("thrusters", []):
		if str(report.group) == "main":
			delivered_main += (report.force_n as Vector3).length()
	result["delivered_main_force_n"] = delivered_main
	result["available_main_force_n"] = main_capacity
	result["actual_output"] = delivered_main / maxf(1.0, float(ship.propulsion.profile.main_force_n))
	# Ideal free-flight braking moves the complete physical assembly. The
	# separate low-speed spool cutoff intentionally retains its conservative
	# hull-mass estimate above.
	var braking_mass: float = maxf(ship.mass, ship.assembly_nominal_mass_kg)
	result["braking_reference_mass_kg"] = braking_mass
	var deceleration: float = main_capacity / braking_mass * float(engine_management.setpoint)
	var angle: float = (-ship.global_basis.z).angle_to(-ship.linear_velocity.normalized()) if speed > 0.001 else 0.0
	var profile: Dictionary = ship.propulsion.profile
	var rates: Vector3 = profile.assisted_rate_rad_s
	if bool(settings.responsive_rotation):
		rates = (rates * 2.5).clamp(Vector3.ZERO, Vector3.ONE * 0.65)
	var rate_scale: float = float(profile.precision_rate_scale) if mode == "precision" else 1.0
	# The first Rapier trial took 8.08 s to reverse at 4.19 m/s.
	# Include finite acceleration/deceleration in the advisory rather than
	# implying that the rate limit is attained instantaneously.
	var angular_accel: Vector3 = profile.angular_acceleration_rad_s2
	if bool(settings.responsive_rotation):
		angular_accel = (profile.brake_angular_acceleration_rad_s2 as Vector3) * 0.55
	var authority: float = float(settings.precision_scale) if mode == "precision" else 1.0
	var turn_rate: float = maxf(0.001, minf(rates.x, rates.y) * rate_scale)
	var turn_accel: float = maxf(0.001, minf(angular_accel.x, angular_accel.y) * authority)
	var slew_angle: float = maxf(0.0, angle - deg_to_rad(3.0))
	var slew_time: float = 2.0 * sqrt(slew_angle / turn_accel) if slew_angle <= turn_rate * turn_rate / turn_accel else slew_angle / turn_rate + turn_rate / turn_accel
	result["ideal_burn_distance_m"] = speed * speed / (2.0 * deceleration) if deceleration > 0.00001 else -1.0
	result["reorientation_floor_m"] = speed * angle / maxf(0.001, maxf(rates.x, rates.y) * rate_scale)
	result["reorientation_estimate_m"] = speed * slew_time
	result["reorientation_estimate_s"] = slew_time
	result["spool_allowance_m"] = speed * float(profile.main_spool_up_s)
	return result
