extends RefCounted
## Bounded circle strafe in an arbitrary plane. No scene, target picking, tool
## firing or physics writes. The caller owns arming, the fixed-step loop and
## command admission, and must send zero demand on every stop or handoff.

var active := false
var reason := "not_started"
var angle_rad := 0.0
var tracking := false
var _radius := 91.0
var _speed := 6.0
var _arc := TAU
var _timeout := 180.0
var _authority := 0.26
var _corridor := 9.0
var _normal := Vector3.UP
var _direction := 1.0
var _main_accel := 4.0
var _pos := Vector3(0.4, 0.3, 0)
var _neg := _pos
var _last_radial := Vector3.ZERO
var _elapsed := 0.0
var _has_sample := false
var _last_offset := Vector3.ZERO
var _last_velocity := Vector3.ZERO

func start(config: Dictionary, profile: Dictionary) -> bool:
	stop("bad_configuration")
	var keys := ["radius_m", "speed_m_s", "arc_deg", "timeout_s", "max_throttle", "corridor_m"]
	var defaults := [91.0, 6.0, 360.0, 180.0, 0.26, 9.0]
	var bounds := [Vector2(10,2000), Vector2(0.5,20), Vector2(1,3600), Vector2(1,1800), Vector2(0.025,1), Vector2(1,100)]
	var values: Array[float] = []
	for key in config:
		if not (key in keys or key in ["normal", "direction"]):
			return false
	for i in range(keys.size()):
		var value: Variant = config.get(keys[i], defaults[i])
		if not (value is float or value is int) or not is_finite(float(value)):
			return false
		if value < bounds[i].x or value > bounds[i].y:
			return false
		values.append(float(value))
	var normal: Variant = config.get("normal", Vector3.UP)
	var direction: Variant = config.get("direction", 1)
	var mass: Variant = profile.get("mass_kg")
	var main: Variant = profile.get("main_force_n")
	var positive: Variant = profile.get("positive_force_n")
	var negative: Variant = profile.get("negative_force_n")
	if not normal is Vector3 or not normal.is_finite() or normal.length_squared() < 0.000001:
		return false
	if not (direction is int or direction is float) or (direction != -1 and direction != 1):
		return false
	if not (mass is float or mass is int) or not (main is float or main is int):
		return false
	if not is_finite(float(mass)) or not is_finite(float(main)) or mass <= 0.0 or main <= 0.0:
		return false
	if not positive is Vector3 or not negative is Vector3 or not positive.is_finite() or not negative.is_finite() or minf(minf(positive.x,positive.y),minf(negative.x,negative.y)) <= 0.0:
		return false
	_radius = values[0]
	_speed = values[1]
	_arc = deg_to_rad(values[2])
	_timeout = values[3]
	_authority = values[4]
	_corridor = values[5]
	_normal = normal.normalized()
	_direction = float(direction)
	_main_accel = float(main)/float(mass)
	_pos = positive / float(mass)
	_neg = negative / float(mass)
	if _corridor >= _radius * 0.75 or _speed * _speed / _radius >= minf(_main_accel * _authority * 0.9,0.9):
		return false
	_elapsed = 0.0
	_has_sample = false
	angle_rad = 0.0
	tracking = false
	_last_radial = Vector3.ZERO
	active = true
	reason = "approach"
	return true

func stop(why: String = "cancelled") -> void:
	active = false
	reason = why

func neutral() -> Dictionary:
	return {"translation":Vector3.ZERO, "rotation":Vector3.ZERO, "main_throttle":0.0,
		"translation_assist":false, "rotation_assist":true, "responsive_rotation":true,
		"constrained_propulsion":true}

func step(dt: float, offset: Vector3, relative_velocity: Vector3, hull: Basis) -> Dictionary:
	var command := neutral()
	if not active:
		return command
	if not is_finite(dt) or dt <= 0.0 or dt > 0.1 or not offset.is_finite() or not relative_velocity.is_finite() or not hull.is_finite() or not hull.is_conformal() or absf(hull.determinant()-1.0)>0.01:
		stop("invalid_sample")
		return command
	_elapsed += dt
	if _elapsed >= _timeout:
		stop("timeout")
		return command
	var height := offset.dot(_normal)
	var planar := offset - _normal * height
	var distance := planar.length()
	if distance < maxf(2.0, _radius-_corridor) or absf(height) > _corridor * 2.0 or (tracking and offset.length() > _radius + _corridor):
		stop("outside_corridor")
		return command
	# A swapped reference/teleport must not count as arc progress. Compare
	# the displacement to the relative velocity integrated across this tick.
	if _has_sample:
		var residual := offset-_last_offset-0.5*dt*(relative_velocity+_last_velocity)
		if not residual.is_finite() or residual.length()>0.25:
			stop("reference_discontinuity")
			return command
	_has_sample = true
	_last_offset = offset
	_last_velocity = relative_velocity
	var radial := planar / distance
	var tangent := _normal.cross(radial) * _direction
	var rv := relative_velocity.dot(radial)
	var tv := relative_velocity.dot(tangent)
	if not tracking and offset.length() <= _radius + minf(_corridor, 6.0) and absf(rv) < maxf(0.4, _speed*0.2) and tv >= _speed*0.8:
		tracking = true
		_last_radial = radial
		reason = "tracking"
	if tracking:
		angle_rad += _direction * atan2(_normal.dot(_last_radial.cross(radial)), _last_radial.dot(radial))
		_last_radial = radial
		if angle_rad >= _arc:
			stop("complete")
			return command
	var forward := -hull.z
	var aim := -offset.normalized()
	var inward := clampf(tv*tv/distance + 0.034*(distance-_radius) + 0.43*rv, 0.0, 0.9)
	var lateral := clampf((_speed-tv)*0.4, -0.31, 0.31)
	var normal_accel := clampf(-0.035*height-0.5*relative_velocity.dot(_normal), -0.25, 0.25)
	var acceleration := -radial*inward + tangent*lateral + _normal*normal_accel
	var inv := hull.transposed()
	var local := inv * acceleration
	var err := forward.cross(aim)
	if err.length_squared() < 0.000001 and forward.dot(aim)<0.0:
		err = hull.y
	var turn := inv * (2.3*err + _normal * _direction * clampf(tv/distance/0.43,-0.4,0.4))
	command.translation = Vector3(clampf(local.x/(_pos.x if local.x>=0 else _neg.x),-1,1),
		clampf(local.y/(_pos.y if local.y>=0 else _neg.y),-1,1),0.0)
	command.rotation = turn.clamp(-Vector3.ONE,Vector3.ONE)
	command.main_throttle = clampf(-local.z/_main_accel,0.0,_authority) if forward.dot(aim)>0.88 else 0.0
	return command
