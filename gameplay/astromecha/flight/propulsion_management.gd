extends RefCounted
## ESDF pilot authority. Pure intent state; never integrates or applies force.
const INITIAL_SETPOINT: float = 0.5
const TAP_STEP: float = 0.025
const ADJUST_PER_S: float = 0.35
var setpoint: float = INITIAL_SETPOINT
var engaged: bool = false
var retrograde_burn: bool = false
var inhibition: String = ""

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
		"retrograde_burn": retrograde_burn, "inhibition": inhibition}
