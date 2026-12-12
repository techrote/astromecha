extends RefCounted
## Exact relative spring transition for constant target acceleration over a step.
## displacement = follower_position - nominal_position; velocity is relative.
## No world-velocity drag: constant-speed coasting has a zero-offset equilibrium.

static func advance(displacement: Vector3, relative_velocity: Vector3, target_acceleration: Vector3, omega: float, damping_ratio: float, delta: float) -> Array[Vector3]:
	if delta <= 0.0:
		return [displacement, relative_velocity]
	var w: float = maxf(omega, 0.001)
	var z: float = maxf(damping_ratio, 0.0)
	var equilibrium: Vector3 = -target_acceleration / (w * w)
	var offset: Vector3 = displacement - equilibrium
	var next_offset: Vector3
	var next_velocity: Vector3
	if absf(z - 1.0) < 0.00001:
		var decay: float = exp(-w * delta)
		var coefficient: Vector3 = relative_velocity + offset * w
		next_offset = (offset + coefficient * delta) * decay
		next_velocity = (relative_velocity - coefficient * w * delta) * decay
	elif z < 1.0:
		var decay_rate: float = z * w
		var oscillation: float = w * sqrt(1.0 - z * z)
		var decay: float = exp(-decay_rate * delta)
		var cosine: float = cos(oscillation * delta)
		var sine_over_frequency: float = sin(oscillation * delta) / oscillation
		next_offset = (offset * cosine + (relative_velocity + offset * decay_rate) * sine_over_frequency) * decay
		next_velocity = (relative_velocity * cosine - (relative_velocity * decay_rate + offset * w * w) * sine_over_frequency) * decay
	else:
		var root: float = sqrt(z * z - 1.0)
		var slow: float = -w * (z - root)
		var fast: float = -w * (z + root)
		var coefficient: Vector3 = (relative_velocity - offset * fast) / (slow - fast)
		var complement: Vector3 = offset - coefficient
		next_offset = coefficient * exp(slow * delta) + complement * exp(fast * delta)
		next_velocity = coefficient * slow * exp(slow * delta) + complement * fast * exp(fast * delta)
	return [next_offset + equilibrium, next_velocity]
