extends RefCounted
## A small port/starboard + up/down step with main off and initial heading kept.
## Caller supplies world displacement since start and relative world velocity.
const MATCH = preload("res://gameplay/astromecha/flight/velocity_match.gd")
var active := false
var reason := "not_started"
var _frame := Basis.IDENTITY
var _goal := Vector3.ZERO
var _max_speed := 1.0
var _timeout := 30.0
var _time := 0.0
var _quiet := 0.0
var _shape = MATCH.new()
var _positive := Vector3.ZERO
var _negative := Vector3.ZERO

func start(offset_m: Vector2, frame: Basis, profile: Dictionary, max_speed: float = 1.0, timeout: float = 30.0) -> bool:
	stop("bad_configuration")
	if not offset_m.is_finite() or offset_m.length()<0.25 or offset_m.length()>12.0 or not _valid_frame(frame):
		return false
	if not is_finite(max_speed) or max_speed<0.15 or max_speed>2.0 or not is_finite(timeout) or timeout<2.0 or timeout>120.0:
		return false
	var pos: Variant = profile.get("positive_force_n")
	var neg: Variant = profile.get("negative_force_n")
	if not pos is Vector3 or not neg is Vector3 or not pos.is_finite() or not neg.is_finite() or minf(minf(pos.x,pos.y),minf(neg.x,neg.y))<=0.0:
		return false
	var mass: Variant = profile.get("mass_kg")
	if not (mass is float or mass is int) or not is_finite(float(mass)) or mass<=0.0:
		return false
	_positive=pos/float(mass)
	_negative=neg/float(mass)
	_frame=frame
	_goal=frame*Vector3(offset_m.x,offset_m.y,0)
	_max_speed=max_speed
	_timeout=timeout
	_time=0.0
	_quiet=0.0
	active=true
	reason="translating"
	return true

func stop(why: String = "cancelled") -> void:
	active=false
	reason=why

func neutral() -> Dictionary:
	return _shape.neutral()

func _valid_frame(value: Basis) -> bool:
	return value.is_finite() and value.is_conformal() and absf(value.determinant()-1.0)<0.01

func step(dt: float, displacement: Vector3, velocity: Vector3, hull: Basis) -> Dictionary:
	if not active: return neutral()
	if not is_finite(dt) or dt<=0.0 or dt>0.1 or not displacement.is_finite() or not velocity.is_finite() or not _valid_frame(hull):
		stop("invalid_sample")
		return neutral()
	_time+=dt
	if _time>=_timeout:
		stop("timeout")
		return neutral()
	if absf(displacement.dot(_frame.z))>0.75 or absf(velocity.dot(_frame.z))>0.25 or hull.z.dot(_frame.z)<0.985 or hull.y.dot(_frame.y)<0.985:
		stop("left_plane")
		return neutral()
	var error := _goal-displacement
	error-=error.dot(_frame.z)*_frame.z
	var planar_velocity := velocity-velocity.dot(_frame.z)*_frame.z
	if error.length()<=0.13 and planar_velocity.length()<=0.06:
		_quiet+=dt
		if _quiet>=0.4: stop("complete")
		return neutral()
	_quiet=0.0
	var desired := (error*0.34).limit_length(_max_speed)
	var local := hull.transposed() * ((desired-planar_velocity)*1.25)
	var cmd := neutral()
	cmd.translation=Vector3(clampf(local.x/(_positive.x if local.x>=0.0 else _negative.x),-1,1),
		clampf(local.y/(_positive.y if local.y>=0.0 else _negative.y),-1,1),0.0)
	return cmd
