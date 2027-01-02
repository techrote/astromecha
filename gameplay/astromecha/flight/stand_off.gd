extends RefCounted
## Near-field movement in ASTROMECHA only. Turn broadside, then use opposed
## side/up RCS to approach and stop at a centre-radius gate. No main engine,
## reverse main thrust, aim/tool commands, collision avoidance or scene writes.
const TEMPLATE = preload("res://gameplay/astromecha/flight/velocity_match.gd")
var active := false
var reason := "idle"
var progress := 0.0
var _shape = TEMPLATE.new()
var _out := Vector3.ZERO
var _heading := Vector3.ZERO
var _previous := Vector3.ZERO
var _last_velocity := Vector3.ZERO
var _positive := Vector3.ZERO
var _negative := Vector3.ZERO
var _gate := 53.0
var _speed := 0.65
var _timeout := 75.0
var _initial := 0.0
var _elapsed := 0.0
var _settled := 0.0
var _brake := 0.1
var _aligned := false

func neutral() -> Dictionary:
	return _shape.neutral()

func stop(why: String = "cancelled") -> void:
	active=false
	reason=why

func start(config: Dictionary, profile: Dictionary, offset: Vector3, relative: Vector3, hull: Basis) -> bool:
	stop("bad_configuration")
	for key in config:
		if not key in ["stand_off_m","speed_m_s","timeout_s"]: return false
	var keys := ["stand_off_m","speed_m_s","timeout_s"]
	var defaults := [53.0,0.65,75.0]
	var limits := [Vector2(12,400),Vector2(0.25,1.2),Vector2(5,180)]
	var values: Array[float] = []
	for i in range(keys.size()):
		var v: Variant = config.get(keys[i],defaults[i])
		if not (v is float or v is int) or not is_finite(float(v)) or v<limits[i].x or v>limits[i].y: return false
		values.append(float(v))
	if not offset.is_finite() or not relative.is_finite() or not hull.is_finite() or not hull.is_conformal() or absf(hull.determinant()-1)>0.01:
		return false
	var distance := offset.length()
	if not is_finite(distance) or distance<values[0]+1.0 or distance>values[0]+30.0:
		reason="outside_entry_range"
		return false
	if relative.length()>0.25:
		reason="match_velocity_first"
		return false
	var mass: Variant = profile.get("mass_kg")
	var pos: Variant = profile.get("positive_force_n")
	var neg: Variant = profile.get("negative_force_n")
	if not (mass is int or mass is float) or not is_finite(float(mass)) or mass<=0.0: return false
	if not pos is Vector3 or not neg is Vector3 or not pos.is_finite() or not neg.is_finite(): return false
	if minf(minf(pos.x,pos.y),minf(neg.x,neg.y))<=0.0: return false
	_positive=pos/float(mass)
	_negative=neg/float(mass)
	_out=offset/distance
	var forward := -hull.z
	_heading=forward-_out*forward.dot(_out)
	if _heading.length_squared()<0.04:
		_heading=Vector3.UP.cross(_out) if absf(_out.y)<0.9 else Vector3.RIGHT.cross(_out)
		# A tie uses the stable world-axis heading above.
		if _heading.dot(forward)<0.0: _heading=-_heading
	# If there is a small residual cross-drift, include it in the plane
	# that the RCS can actually control. Otherwise it persists along hull Z.
	var tangent_velocity := relative-_out*relative.dot(_out)
	if tangent_velocity.length()>0.015:
		var controllable := _out.cross(tangent_velocity).normalized()
		if controllable.dot(_heading)<0.0: controllable=-controllable
		_heading=controllable
	_heading=_heading.normalized()
	_gate=values[0]
	_speed=values[1]
	_timeout=values[2]
	_initial=distance-_gate
	_previous=offset
	_last_velocity=relative
	_elapsed=0.0
	_settled=0.0
	_brake=minf(minf(_positive.x,_positive.y),minf(_negative.x,_negative.y))*0.4
	progress=0.0
	_aligned=false
	active=true
	reason="aligning_rcs"
	return true

func step(dt: float, offset: Vector3, relative: Vector3, hull: Basis) -> Dictionary:
	var cmd := neutral()
	if not active: return cmd
	if not is_finite(dt) or dt<=0 or dt>0.1 or not offset.is_finite() or not relative.is_finite() or not hull.is_finite() or not hull.is_conformal() or absf(hull.determinant()-1)>0.01:
		stop("invalid_sample")
		return cmd
	_elapsed+=dt
	if _elapsed>=_timeout:
		stop("timeout")
		return cmd
	var continuity := offset-_previous-0.5*dt*(relative+_last_velocity)
	if not continuity.is_finite() or continuity.length()>0.25:
		stop("reference_discontinuity")
		return cmd
	_previous=offset
	_last_velocity=relative
	var distance := offset.length()
	if not is_finite(distance) or distance<_gate-0.45:
		stop("inside_stand_off_floor")
		return cmd
	if relative.length()>_speed+0.5 or absf(offset.dot(_heading))>0.85 or absf(relative.dot(_heading))>0.30:
		stop("left_approach_corridor")
		return cmd
	var error := _out*_gate-offset
	var planar_error := error-error.dot(_heading)*_heading
	progress=clampf(1.0-planar_error.length()/_initial,0,1)
	if planar_error.length()<=0.16 and absf(distance-_gate)<=0.16 and relative.length()<=0.08:
		_settled+=dt
		reason="settling"
		if _settled>=0.5:
			progress=1.0
			stop("complete")
		return cmd
	_settled=0.0
	var forward := -hull.z
	var angle := forward.angle_to(_heading)
	var turn := forward.cross(_heading)
	if turn.length_squared()<0.000001 and forward.dot(_heading)<0.0: turn=hull.y
	var inv := hull.transposed()
	cmd.rotation=(inv*turn.normalized()*minf(angle*2.2,1.0)).clamp(-Vector3.ONE,Vector3.ONE)
	# No approach demand until the RCS axes can act in the closing plane.
	if angle>deg_to_rad(4.0) or (not _aligned and angle>deg_to_rad(1.5)):
		_aligned=false
		reason="aligning_rcs"
		return cmd
	_aligned=true
	reason="closing" if planar_error.length()>0.8 else "braking"
	var leak := absf(offset.dot(_heading))
	# As the axial guard approaches, reduce closing demand while the side
	# thrusters still have room to brake. A breached guard never keeps driving.
	var cap := _speed*clampf((0.80-leak)/0.32,0,1)
	var desired := planar_error.normalized()*minf(cap,minf(0.75*planar_error.length(),sqrt(2.0*_brake*planar_error.length())))
	var local := inv*((desired-relative)*1.35)
	cmd.translation=Vector3(clampf(local.x/(_positive.x if local.x>=0.0 else _negative.x),-0.75,0.75),
		clampf(local.y/(_positive.y if local.y>=0.0 else _negative.y),-0.75,0.75),0.0)
	return cmd
