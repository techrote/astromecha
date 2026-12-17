extends RefCounted
## Experimental gameplay transmission. An impact can feed contact-axis travel
## into the existing arm servos; this state machine never writes rigid state.
const APPROACH_S := 0.55
const CONTACT_S := 0.22
const COOLDOWN_S := 0.45
const APPROACH_M := 0.60
const RACK_MAX_M := 0.48
const RACK_RATE_M_S := 3.2
const METRES_PER_RADIAN := 25.0
const MIN_FACE := 0.30
const MIN_IMPULSE_NS := 0.5

var phase := "idle"
var axis := Vector3.ZERO
var travel_m := 0.0
var peak_rack_m := 0.0
var _clock := 0.0
var _last_free_omega := Vector3.ZERO
var _spin_axis := Vector3.ZERO
var _collider_id := 0
var _generation := 0

func start(direction: Vector3, omega: Vector3) -> bool:
	if phase != "idle" or not direction.is_finite() or direction.length_squared() < 0.01 or not omega.is_finite():
		return false
	axis = direction.normalized()
	_last_free_omega = omega
	peak_rack_m = 0.0
	_clock = APPROACH_S
	phase = "approach"
	return true

func contact_body_id() -> int:
	return _collider_id

func cancel() -> void:
	if phase == "approach" or phase == "loaded":
		_finish()

func _finish() -> void:
	phase = "recovery"
	_clock = COOLDOWN_S
	travel_m = 0.0

func step(dt: float, omega: Vector3, contact: Dictionary) -> void:
	if phase == "idle" or dt <= 0.0:
		return
	_clock -= dt
	if phase == "recovery":
		if _clock <= 0.0:
			phase = "idle"
		return
	var face := 0.0
	if not contact.is_empty():
		face = -(contact.normal as Vector3).dot(axis)
	var seated := face >= MIN_FACE
	if phase == "approach":
		travel_m = move_toward(travel_m, APPROACH_M, RACK_RATE_M_S * dt)
		if seated and float(contact.impulse_ns) >= MIN_IMPULSE_NS:
			phase = "loaded"
			_clock = CONTACT_S
			_collider_id = int(contact.id)
			_generation = int(contact.generation)
			_spin_axis = (contact.lever as Vector3).cross(contact.normal).normalized()
			# First post-contact rate is compared to the last unseated rate.
		else:
			_last_free_omega = omega
			if _clock <= 0.0:
				_finish()
			return
	if not seated or int(contact.id) != _collider_id or int(contact.generation) != _generation or _clock <= 0.0:
		_finish()
		return
	# Bidirectional clutch: either rotation sense feeds the same rack.
	var induced_spin := absf((omega - _last_free_omega).dot(_spin_axis))
	var remaining := RACK_MAX_M - peak_rack_m
	var rack_step := clampf(induced_spin * METRES_PER_RADIAN * face * face, 0.0, RACK_RATE_M_S) * dt
	var gain := minf(remaining, rack_step)
	peak_rack_m += gain
	travel_m += gain

func snapshot() -> Dictionary:
	return {"phase":phase, "axis_world":axis, "travel_m":travel_m, "rack_travel_m":peak_rack_m}
