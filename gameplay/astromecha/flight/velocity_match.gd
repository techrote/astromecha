extends RefCounted
## Match the caller's reference velocity. No scene access or target acquisition.
## This is not position hold: it relinquishes control once the error settles.
var active := false
var reason := "not_started"
var _timer := 0.0
var _quiet := 0.0
var _timeout := 45.0
var _tolerance := 0.12
var _settle := 0.5
var _throttle := 0.35
var _rcs := 0.85
var _gain := 0.9
var _main := 0.0
var _positive := Vector3.ZERO
var _negative := Vector3.ZERO

func start(config: Dictionary, profile: Dictionary) -> bool:
	stop("bad_configuration")
	var keys := ["timeout_s","tolerance_m_s","settle_s","max_throttle","max_rcs","gain_per_s"]
	var defaults := [45.0,0.12,0.5,0.35,0.85,0.9]
	var bounds := [Vector2(1,180),Vector2(0.03,1),Vector2(0.1,5),Vector2(0,1),Vector2(0,1),Vector2(0.1,2)]
	var settings: Array[float] = []
	for key in config:
		if not key in keys: return false
	for i in range(keys.size()):
		var v: Variant = config.get(keys[i],defaults[i])
		if not (v is float or v is int) or not is_finite(float(v)) or v<bounds[i].x or v>bounds[i].y: return false
		settings.append(float(v))
	var mass: Variant = profile.get("mass_kg")
	var force: Variant = profile.get("main_force_n")
	var pos: Variant = profile.get("positive_force_n")
	var neg: Variant = profile.get("negative_force_n")
	if not (mass is float or mass is int) or not (force is float or force is int): return false
	if not is_finite(float(mass)) or not is_finite(float(force)) or mass<=0 or force<=0: return false
	if not pos is Vector3 or not neg is Vector3 or not pos.is_finite() or not neg.is_finite(): return false
	if minf(minf(pos.x,pos.y),minf(neg.x,neg.y))<=0: return false
	if settings[3]<=0 and settings[4]<=0: return false
	_timeout=settings[0]
	_tolerance=settings[1]
	_settle=settings[2]
	_throttle=settings[3]
	_rcs=settings[4]
	_gain=settings[5]
	_main=float(force)/float(mass)
	_positive=pos/float(mass)
	_negative=neg/float(mass)
	_timer=0.0
	_quiet=0.0
	active=true
	reason="matching"
	return true

func stop(why: String = "cancelled") -> void:
	active=false
	reason=why

func neutral() -> Dictionary:
	return {"translation":Vector3.ZERO,"rotation":Vector3.ZERO,"main_throttle":0.0,
		"translation_assist":false,"rotation_assist":true,"responsive_rotation":true,
		"constrained_propulsion":true}

func step(dt: float, velocity_error: Vector3, hull: Basis) -> Dictionary:
	var cmd := neutral()
	if not active: return cmd
	if not is_finite(dt) or dt<=0 or dt>0.1 or not velocity_error.is_finite() or not hull.is_finite() or not hull.is_conformal() or absf(hull.determinant()-1.0)>0.01:
		stop("invalid_sample")
		return cmd
	_timer+=dt
	if _timer>=_timeout:
		stop("timeout")
		return cmd
	var speed := velocity_error.length()
	if not is_finite(speed):
		stop("invalid_sample")
		return cmd
	if speed<=_tolerance:
		_quiet+=dt
		if _quiet>=_settle: stop("complete")
		return cmd
	_quiet=0.0
	var aim := -velocity_error/speed
	var forward := -hull.z
	var dot := clampf(forward.dot(aim),-1,1)
	var cross := forward.cross(aim)
	var angle := atan2(cross.length(),dot)
	var turn := cross.normalized() if cross.length_squared()>1.0e-8 else hull.y if dot < 0 else Vector3.ZERO
	var to_local := hull.transposed()
	if _throttle>0: cmd.rotation=(to_local*turn*minf(angle*2.3,1.0)).clamp(-Vector3.ONE,Vector3.ONE)
	var local := to_local * (-velocity_error*_gain)
	cmd.translation=Vector3(clampf(local.x/(_positive.x if local.x>=0 else _negative.x),-_rcs,_rcs),
		clampf(local.y/(_positive.y if local.y>=0 else _negative.y),-_rcs,_rcs),0.0)
	# No main burn during the flip; neither RCS axis has axial authority.
	if dot>0.94: cmd.main_throttle=clampf(-local.z/_main,0,_throttle)
	return cmd
