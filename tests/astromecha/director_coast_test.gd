extends SceneTree
## Observer-only unit check; does not instantiate or pilot the game.
const COAST = preload("res://gameplay/astromecha/flight/director_coast.gd")

var failures: int = 0

func _check(condition: bool, label: String) -> void:
	if condition: return
	failures+=1
	push_error(label)

func _initialize() -> void:
	var identity := {"session":"run-a","tick":112,"generation":5,"queued_generation":5,
		"queue_revision":7,"target_id":689,"lock_revision":3}
	var end_motion := {"position":Vector3(51.173,0,0),
		"velocity":Vector3(2.5,2.9,0),"reference":Vector3.ZERO,"reference_velocity":Vector3(1.5,0,0)}
	var terminal := COAST.sample(identity,end_motion)
	_check(terminal.reference_state=="locked","target observed")
	_check(is_equal_approx(terminal.opening_m_s,1.0),"positive opening sign, reference velocity removed")
	_check(is_equal_approx(terminal.transverse_m_s,2.9),"orthogonal relative speed")
	_check(terminal.surface_clearance_m==null,"centre range is not clearance")
	identity.tick=670
	end_motion.position=Vector3(59.259,0,0)
	var current := COAST.sample(identity,end_motion)
	var delta := COAST.compare(terminal,current)
	_check(is_equal_approx(delta.range_change_m,8.086) and delta.ticks_since_end==558,"coast bound to same reference")
	_check(is_equal_approx(terminal.range_m,51.173) and terminal.tick==112,"terminal stays immutable")
	var changed := current.duplicate(true)
	changed.lock_revision=4
	_check(COAST.compare(terminal,changed).is_empty(),"same body re-lock refused")
	changed=current.duplicate(true)
	changed.session="run-b"
	_check(COAST.compare(terminal,changed).is_empty(),"restarted session refused")
	changed=current.duplicate(true)
	changed.tick=111
	_check(COAST.compare(terminal,changed).is_empty(),"out-of-order sample refused")
	changed=current.duplicate(true)
	changed.range_m=-1
	_check(COAST.compare(terminal,changed).is_empty(),"negative range refused")
	identity.generation=6
	_check(COAST.sample(identity,end_motion).reference_state=="ship_changed","replaced body distinct")
	identity.generation=5
	end_motion.position=Vector3.ZERO
	_check(COAST.sample(identity,end_motion).opening_m_s==null,"coincident centre has no axis")
	end_motion.position=Vector3.INF
	_check(COAST.sample(identity,end_motion).reference_state=="invalid_motion","non-finite sample refused")
	end_motion.erase("reference")
	var lost := COAST.sample(identity,end_motion)
	_check(lost.reference_state=="reference_changed" and lost.range_m==null,"never fall back to another target")
	identity.target_id=0
	_check(COAST.sample(identity,end_motion).reference_state=="world","no-reference routine retains world speed")
	_check(COAST.sample(identity,{}).reference_state=="no_ship","missing ship is not zero speed")
	print("Director coast observer: ", 15-failures, "/15")
	quit(0 if failures==0 else 1)
