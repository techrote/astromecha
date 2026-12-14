extends RefCounted
## ESDF pilot authority. Pure intent state; never integrates or applies force.
const INITIAL_SETPOINT: float = 0.5
const TAP_STEP: float = 0.025
const ADJUST_PER_S: float = 0.35
const HOLD_ONSET_S: float = 0.20
var setpoint: float = INITIAL_SETPOINT
var engaged: bool = false
var retrograde_burn: bool = false
var inhibition: String = ""
var adjustment_sequence: int = 0
var last_adjustment_direction: int = 0
var held_axis: int = 0
var held_up_ticks: int = 0
var held_down_ticks: int = 0
var held_up_s: float = 0.0
var held_down_s: float = 0.0
var adjusting_up_s: float = 0.0
var adjusting_down_s: float = 0.0
var hold_run_s: float = 0.0
var hold_run_axis: int = 0
var tap_up_count: int = 0
var tap_down_count: int = 0

func tap_adjust(direction: int) -> void:
	# Fresh presses are admitted once by the input adapter, independently of
	# OS repeat. A deliberate hold begins continuous adjustment after 0.20 s;
	# short presses remain precise even when browser dispatch spans several ticks.
	var axis: int = clampi(direction, -1, 1)
	if axis == 0:
		return
	adjustment_sequence += 1
	last_adjustment_direction = axis
	hold_run_s = 0.0
	hold_run_axis = axis
	if axis > 0:
		tap_up_count += 1
	else:
		tap_down_count += 1
	adjust(float(axis) * TAP_STEP)

func hold_adjust(direction: int, delta: float) -> void:
	held_axis = clampi(direction, -1, 1)
	if not is_finite(delta) or delta <= 0.0:
		return
	if held_axis != hold_run_axis or held_axis == 0:
		hold_run_s = 0.0
		hold_run_axis = held_axis
	var previous_run_s: float = hold_run_s
	if held_axis != 0:
		hold_run_s += delta
	var adjusting_delta: float = maxf(0.0, hold_run_s - HOLD_ONSET_S) - maxf(0.0, previous_run_s - HOLD_ONSET_S)
	if held_axis > 0:
		held_up_ticks += 1
		held_up_s += delta
		adjusting_up_s += adjusting_delta
	elif held_axis < 0:
		held_down_ticks += 1
		held_down_s += delta
		adjusting_down_s += adjusting_delta
	adjust(float(held_axis) * ADJUST_PER_S * adjusting_delta)

func adjust(amount: float) -> void:
	if is_finite(amount):
		setpoint = clampf(setpoint + amount, 0.0, 1.0)

func toggle(retro_requested: bool, retro_ready: bool) -> bool:
	if engaged:
		cut()
		return false
	if retro_requested and not retro_ready:
		cut("RETROGRADE NOT READY — RELEASE / REALIGN")
		return false
	engaged = true
	retrograde_burn = retro_requested
	inhibition = ""
	return true

func cut(reason: String = "") -> void:
	engaged = false
	retrograde_burn = false
	inhibition = reason

func effective() -> float:
	return setpoint if engaged else 0.0

func observation() -> Dictionary:
	return {"setpoint": setpoint, "engaged": engaged, "effective": effective(),
		"retrograde_burn": retrograde_burn, "inhibition": inhibition,
		"adjustment": {"schema": 2, "hold_onset_s": HOLD_ONSET_S,
			"sequence": adjustment_sequence, "last_direction": last_adjustment_direction,
			"held_axis": held_axis, "up_ticks": held_up_ticks, "down_ticks": held_down_ticks,
			"up_s": held_up_s, "down_s": held_down_s,
			"up_adjusting_s": adjusting_up_s, "down_adjusting_s": adjusting_down_s,
			"current_hold_s": hold_run_s,
			"up_taps": tap_up_count, "down_taps": tap_down_count}}
