extends RefCounted
## Short, hull-local translation from a timed pair of dedicated boost jets.
## The pair discharges through the centre of mass, never sets body velocity,
## and cannot be used as a forward or reverse engine.

const DURATION_S: float = 0.40
const REARM_S: float = 2.00
const ACCEL_M_S2: float = 3.0
const JET_SPACING_M: float = 1.20
var active_direction := Vector3.ZERO
var remaining_s: float = 0.0
var rearm_in_s: float = 0.0
var _had_demand: bool = false

static func valid_direction(direction: Variant) -> bool:
	return direction is Vector3 and direction in [Vector3.ZERO, Vector3.LEFT, Vector3.RIGHT, Vector3.UP, Vector3.DOWN]

func step(delta: float, demand: Vector3, nominal_mass_kg: float) -> float:
	if delta <= 0.0 or not is_finite(delta):
		return 0.0
	if not valid_direction(demand):
		demand = Vector3.ZERO
	if demand != active_direction:
		remaining_s = 0.0
		active_direction = Vector3.ZERO
	if demand != Vector3.ZERO and not _had_demand and rearm_in_s <= 0.0000001:
		remaining_s = DURATION_S
		rearm_in_s = REARM_S
		active_direction = demand
	_had_demand = demand != Vector3.ZERO
	rearm_in_s = maxf(rearm_in_s - delta, 0.0)
	var burn_s: float = minf(remaining_s, delta)
	remaining_s = maxf(remaining_s - delta, 0.0)
	# Interval-mean force keeps the last partial tick from adding impulse.
	var force_n: float = nominal_mass_kg * ACCEL_M_S2 * burn_s / delta
	if force_n == 0.0:
		active_direction = Vector3.ZERO
	return force_n
