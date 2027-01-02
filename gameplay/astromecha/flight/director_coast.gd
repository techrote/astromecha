extends RefCounted
## Read-only queue handoff evidence. Does not issue or authorize commands.
const OBSERVATION = preload("res://gameplay/astromecha/flight/flight_observation.gd")

static func sample(identity: Dictionary, motion: Dictionary) -> Dictionary:
	var result := identity.duplicate(true)
	result.merge({"world_speed_m_s":null,"range_m":null,"relative_m_s":null,
		"opening_m_s":null,"transverse_m_s":null,"surface_clearance_m":null,
		"reference_state":"no_ship"},true)
	if motion.is_empty(): return result
	var velocity: Vector3 = motion.velocity
	if velocity.is_finite() and is_finite(velocity.length()): result.world_speed_m_s=velocity.length()
	if int(identity.generation)!=int(identity.queued_generation):
		result.reference_state="ship_changed"
	elif int(identity.target_id)==0:
		result.reference_state="world"
	elif not motion.has("reference"):
		result.reference_state="reference_changed"
	else:
		var cues := OBSERVATION.sample(motion.position,velocity,motion.reference,motion.reference_velocity)
		if cues.range_m!=null and cues.relative_speed_m_s!=null:
			result.reference_state="locked"
			result.range_m=cues.range_m
			result.relative_m_s=cues.relative_speed_m_s
			result.opening_m_s=-float(cues.closing_m_s) if cues.closing_m_s!=null else null
			result.transverse_m_s=cues.lateral_m_s
		else:
			result.reference_state="invalid_motion"
	return result

static func compare(terminal: Dictionary, current: Dictionary) -> Dictionary:
	if terminal.is_empty() or current.is_empty(): return {}
	if terminal.get("reference_state")!="locked" or current.get("reference_state")!="locked": return {}
	for key: String in ["session","generation","target_id","lock_revision"]:
		if terminal.get(key)!=current.get(key): return {}
	if int(current.tick)<int(terminal.tick): return {}
	var previous: float = float(terminal.range_m)
	var latest: float = float(current.range_m)
	if not is_finite(previous) or not is_finite(latest) or minf(previous,latest)<0.0: return {}
	return {"range_change_m":latest-previous,"ticks_since_end":int(current.tick)-int(terminal.tick)}
