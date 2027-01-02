extends RefCounted
## Single-run owner of a gameplay maneuver; no physics writes or input injection.
const STAND_OFF = preload("res://gameplay/astromecha/flight/stand_off.gd")
const STRAFE = preload("res://gameplay/astromecha/flight/circle_strafe.gd")
const MATCH = preload("res://gameplay/astromecha/flight/velocity_match.gd")
const STEP = preload("res://gameplay/astromecha/flight/planar_step.gd")

var active := false
var kind := ""
var reason := "idle"
var elapsed_s := 0.0
var progress := 0.0
var _pilot: RefCounted
var _ship: WeakRef
var _reference: WeakRef
var _point := Vector3.ZERO
var _origin := Vector3.ZERO
var _generation := -1
var _travel_limit := 60.0
var _arc_deg := 45.0
var _initial_error := 0.0
var _step_axis := Vector3.BACK
var axial_coast_m := 0.0
var matching_body := false
var stand_off_m := 0.0

func neutral() -> Dictionary:
	return {"translation":Vector3.ZERO,"rotation":Vector3.ZERO,"main_throttle":0.0,
		"brake":false,"constrained_propulsion":true,"translation_assist":false,
		"rotation_assist":false,"responsive_rotation":true}

func stop(why: String = "cancelled") -> void:
	active=false
	reason=why
	if _pilot!=null: _pilot.stop(why)
	_pilot=null
	_ship=null
	_reference=null

func start(action: String, options: Dictionary, body: RigidBody3D, reference: Variant = null) -> bool:
	if active: return false
	stop("bad_configuration")
	if not is_instance_valid(body) or not body.is_inside_tree() or body.is_queued_for_deletion() or not body.global_position.is_finite():
		return false
	var config := options.duplicate()
	matching_body=false
	stand_off_m=0.0
	axial_coast_m=0.0
	var travel: Variant = config.get("travel_limit_m",60.0)
	config.erase("travel_limit_m")
	if not (travel is float or travel is int) or not is_finite(float(travel)) or travel<1 or travel>180: return false
	_travel_limit=float(travel)
	_origin=body.global_position
	var basis := body.global_basis.orthonormalized()
	if not basis.is_finite(): return false
	var profile: Dictionary = body.propulsion.profile
	var reference_body: RigidBody3D
	if reference is RigidBody3D:
		if not is_instance_valid(reference) or reference==body or not reference.is_inside_tree() or reference.is_queued_for_deletion(): return false
		if not reference.global_position.is_finite() or not reference.linear_velocity.is_finite(): return false
		reference_body=reference
	elif reference!=null and (not reference is Vector3 or not reference.is_finite()):
		return false
	match action:
		"circle":
			if reference==null: return false
			var strafe=STRAFE.new()
			if not strafe.start(config,profile): return false
			_point=reference if reference is Vector3 else reference_body.global_position
			var distance := body.global_position.distance_to(_point)
			var radius := float(config.get("radius_m",91.0))
			var corridor := float(config.get("corridor_m",9.0))
			if distance<radius-corridor or distance>radius+corridor+15:
				reason="start_outside_range"
				return false
			_arc_deg=float(config.get("arc_deg",360.0))
			_pilot=strafe
		"match":
			# Vector3 is a world velocity here; a body supplies a moving reference.
			var matcher=MATCH.new()
			if not matcher.start(config,profile): return false
			_point=reference if reference is Vector3 else Vector3.ZERO
			var speed: Vector3 = reference_body.linear_velocity if reference_body!=null else _point
			_initial_error=(body.linear_velocity-speed).length()
			if not is_finite(_initial_error): return false
			matching_body=reference_body!=null
			_pilot=matcher
		"approach":
			if reference==null: return false
			_point=reference if reference is Vector3 else reference_body.global_position
			var ref_velocity := reference_body.linear_velocity if reference_body!=null else Vector3.ZERO
			var approach=STAND_OFF.new()
			if not approach.start(config,profile,body.global_position-_point,body.linear_velocity-ref_velocity,basis):
				reason=approach.reason
				return false
			stand_off_m=float(config.get("stand_off_m",53.0))
			_pilot=approach
		"step":
			if reference!=null: return false
			for key in config:
				if not key in ["offset_m","speed_m_s","timeout_s"]: return false
			var offset: Variant = config.get("offset_m",Vector2.ZERO)
			var speed: Variant = config.get("speed_m_s",1.0)
			var timeout: Variant = config.get("timeout_s",30.0)
			if not offset is Vector2 or not (speed is float or speed is int) or not (timeout is float or timeout is int): return false
			var planar=STEP.new()
			if not planar.start(offset,basis,profile,float(speed),float(timeout)): return false
			_step_axis=basis.z
			_initial_error=offset.length()
			_point=basis*Vector3(offset.x,offset.y,0)
			_pilot=planar
		_:
			return false
	_ship=weakref(body)
	_reference=weakref(reference_body) if reference_body!=null else null
	_generation=body.generation
	kind=action
	progress=0.0
	elapsed_s=0.0
	active=true
	reason="approach" if kind=="circle" else ("aligning_rcs" if kind=="approach" else "running")
	return true

func tick(dt: float, body: RigidBody3D) -> Dictionary:
	if not active: return neutral()
	if not is_instance_valid(body) or body.is_queued_for_deletion() or _ship.get_ref()!=body or body.generation!=_generation:
		stop("body_replaced")
		return neutral()
	var target: RigidBody3D
	if _reference!=null:
		target=_reference.get_ref() as RigidBody3D
		if target==null or target.is_queued_for_deletion() or not target.is_inside_tree():
			stop("reference_lost")
			return neutral()
	var displacement := body.global_position-_origin
	if not displacement.is_finite() or not is_finite(dt) or dt<=0 or dt>0.1:
		stop("invalid_sample")
		return neutral()
	if kind!="circle" and displacement.length()>_travel_limit:
		stop("travel_limit")
		return neutral()
	elapsed_s+=dt
	var frame := body.global_basis.orthonormalized()
	var speed := body.linear_velocity
	var cmd: Dictionary
	match kind:
		"circle":
			var centre := target.global_position if target!=null else _point
			cmd=_pilot.step(dt,body.global_position-centre,speed-(target.linear_velocity if target!=null else Vector3.ZERO),frame)
			reason=_pilot.reason
			progress=clampf(rad_to_deg(_pilot.angle_rad)/_arc_deg,0,1)
		"approach":
			var centre := target.global_position if target!=null else _point
			var reference_velocity := target.linear_velocity if target!=null else Vector3.ZERO
			cmd=_pilot.step(dt,body.global_position-centre,speed-reference_velocity,frame)
			reason=_pilot.reason
			progress=_pilot.progress
		"match":
			var desired := target.linear_velocity if target!=null else _point
			var error := speed-desired
			cmd=_pilot.step(dt,error,frame)
			progress=clampf(1.0-error.length()/maxf(0.12,_initial_error),0,1) if error.is_finite() else 0.0
		_:
			cmd=_pilot.step(dt,displacement,speed,frame)
			axial_coast_m=displacement.dot(_step_axis)
			var planar_error := _point-(displacement-_step_axis*axial_coast_m)
			progress=clampf(1.0-planar_error.length()/_initial_error,0,1)
	if not _pilot.active:
		var result: String = _pilot.reason
		if result=="complete": progress=1.0
		stop(result)
		return neutral()
	return cmd
