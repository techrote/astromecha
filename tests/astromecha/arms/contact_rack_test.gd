extends SceneTree

const RACK = preload("res://gameplay/astromecha/arms/contact_rack.gd")
const DT := 1.0 / 60.0
var failures := 0
var count := 0

func check(condition: bool, message: String) -> void:
	count += 1
	if not condition:
		failures += 1
		push_error(message)

func contact(face_deg: float, body_id := 11, generation := 2) -> Dictionary:
	return {"normal":Vector3.BACK.rotated(Vector3.UP, deg_to_rad(face_deg)), "id":body_id,
		"generation":generation, "lever":Vector3.RIGHT, "impulse_ns":50.0}

func stroke(face_deg: float, induced_spin: float, before := Vector3.ZERO) -> float:
	var rack = RACK.new()
	rack.start(Vector3.FORWARD, before)
	for i in range(9):
		rack.step(DT, before + Vector3.DOWN * induced_spin, contact(face_deg))
	return rack.peak_rack_m

func _initialize() -> void:
	var planted := stroke(0.0, 0.112)
	var glancing := stroke(65.0, 0.112)
	check(planted > 0.20 and planted <= RACK.RACK_MAX_M, "square plant follows through within travel stop")
	check(glancing > 0.0 and glancing < planted * 0.4, "glancing land gives a shorter kick")
	check(stroke(80.0, 0.8) == 0.0, "skimming out of seated cone does not engage")
	check(stroke(0.0, 0.0, Vector3.DOWN * 1.0) == 0.0, "existing roll cannot feed rack")
	check(is_equal_approx(stroke(0.0, -0.112), planted), "bidirectional clutch rectifies the opposite twist")
	check(is_equal_approx(stroke(0.0, 0.112, Vector3.DOWN * 1.0), planted), "incremental twist, not absolute angular rate")
	check(stroke(0.0, 100.0) <= RACK.RACK_MAX_M, "extreme twist saturates")
	var rack = RACK.new()
	check(not rack.start(Vector3.ZERO, Vector3.ZERO), "no zero-axis request")
	check(rack.start(Vector3.FORWARD, Vector3.ZERO), "ready to punch")
	for i in range(36):
		rack.step(DT, Vector3.DOWN, {})
	check(rack.peak_rack_m == 0.0 and rack.phase == "recovery", "air swing adds no rack stroke")
	check(not rack.start(Vector3.FORWARD, Vector3.ZERO), "cooldown denies repeat")
	for i in range(28): rack.step(DT, Vector3.ZERO, {})
	check(rack.start(Vector3.FORWARD, Vector3.ZERO), "can re-arm after cooldown")
	var weak := contact(0)
	weak.impulse_ns = RACK.MIN_IMPULSE_NS * 0.1
	rack.step(DT, Vector3.DOWN, weak)
	check(rack.phase == "approach" and rack.peak_rack_m == 0.0, "only a load-bearing impact seats rack")
	rack.step(DT, Vector3.DOWN * 2, contact(0))
	check(rack.phase == "loaded", "seated on same face")
	rack.step(DT, Vector3.DOWN * 2, contact(0, 11, 3))
	check(rack.phase == "recovery" and rack.travel_m == 0.0, "material generation change ends stroke")
	for kind in range(3):
		rack = RACK.new()
		rack.start(Vector3.FORWARD, Vector3.ZERO)
		rack.step(DT, Vector3.DOWN, contact(0))
		var old_travel: float = rack.peak_rack_m
		if kind == 0: rack.step(DT, Vector3.DOWN * 2, {})
		if kind == 1: rack.step(DT, Vector3.DOWN * 2, contact(0, 12))
		if kind == 2: rack.cancel()
		check(rack.phase == "recovery" and rack.travel_m == 0.0 and rack.peak_rack_m == old_travel,
			"release, changed body or cancel never adds travel: %d" % kind)
	print("ASTROMECHA_CONTACT_RACK_RESULT ", JSON.stringify({"checks":count,"failures":failures,
		"square_m":planted,"glance_m":glancing,"engine":Engine.get_version_info().string,"backend":PhysicsServer3D.get_class()}))
	quit(0 if failures == 0 else 1)
