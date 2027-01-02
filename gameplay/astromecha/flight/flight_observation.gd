extends RefCounted
## Read-only pilot cues. World-frame inputs; positive closing means getting nearer.
static func sample(position: Vector3, velocity: Vector3, reference: Vector3, reference_velocity: Vector3) -> Dictionary:
	var result := {"world_speed_m_s":null,"relative_speed_m_s":null,"range_m":null,
		"closing_m_s":null,"lateral_m_s":null}
	if velocity.is_finite() and is_finite(velocity.length()): result.world_speed_m_s=velocity.length()
	if not position.is_finite() or not velocity.is_finite() or not reference.is_finite() or not reference_velocity.is_finite():
		return result
	var relative := velocity-reference_velocity
	var offset := reference-position
	var distance := offset.length()
	if not is_finite(distance) or not is_finite(relative.length()): return result
	result.relative_speed_m_s=relative.length()
	result.range_m=distance
	if distance<0.01: return result
	var toward := offset/distance
	var closing := relative.dot(toward)
	result.closing_m_s=closing
	result.lateral_m_s=(relative-toward*closing).length()
	return result
