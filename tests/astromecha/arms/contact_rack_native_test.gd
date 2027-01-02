extends SceneTree
const ARM = preload("res://gameplay/astromecha/arms/physical_arm.gd")
const CONFIG = preload("res://gameplay/astromecha/arms/mechanical_config.gd")

class MaterialFace extends RigidBody3D:
	var generation := 1
	func get_cell(_id: int) -> Dictionary: return {"id": 1}

var failures := 0
var checks := 0

func _initialize() -> void: _run.call_deferred()
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)

func body(node: RigidBody3D, position: Vector3, dimensions: Vector3, mass: float, layer: int, initial_v: Vector3) -> RigidBody3D:
	node.position = position
	node.mass = mass
	node.inertia = CONFIG.box_inertia(mass, dimensions)
	node.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	node.gravity_scale = 0.0
	node.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	node.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	node.linear_damp = 0.0
	node.angular_damp = 0.0
	node.can_sleep = false
	node.collision_layer = layer
	node.collision_mask = 3
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = dimensions
	shape.shape = box
	node.add_child(shape)
	root.add_child(node)
	node.linear_velocity = initial_v
	node.force_update_transform()
	return node

func trial(with_face: bool, speed: float, gap: float) -> Dictionary:
	var initial := Vector3(0, 0, -speed)
	var hull := body(RigidBody3D.new(), Vector3.ZERO, Vector3(3.7, 4.4, 3.3), 12800.0, 1, initial)
	var arm = ARM.new()
	root.add_child(arm)
	check(arm.configure(hull, {"contact_rack":true}), "physical arm configured")
	var wall: RigidBody3D
	if with_face:
		var pad: Vector3 = arm.pad_world()
		wall = body(MaterialFace.new(), pad + Vector3(0.0, 0.0, -(3.0 + gap)), Vector3(8,8,6), 400000.0, 2, Vector3.ZERO)
	await physics_frame
	await process_frame
	check(arm.request_punch(), "punch accepted")
	var peak := 0.0
	var phases: Dictionary = {}
	var max_hull_spin := 0.0
	var pad_impulse := 0.0
	for i in range(55):
		await physics_frame
		await process_frame
		var state: Dictionary = arm.snapshot()
		var rack: Dictionary = state.contact_rack
		peak = maxf(peak, float(rack.rack_travel_m))
		phases[rack.phase] = true
		max_hull_spin = maxf(max_hull_spin, hull.angular_velocity.length())
		for c: Dictionary in state.contacts:
			if c.link_id == arm.end_effector.get_instance_id() and is_instance_valid(wall) and c.collider_id == wall.get_instance_id():
				pad_impulse = maxf(pad_impulse, (c.impulse_ns as Vector3).length())
	var measured := {"travel_m":peak, "phases":phases.keys(), "max_hull_spin_rad_s":max_hull_spin, "pad_impulse_ns":pad_impulse,
		"structurally_enabled":arm.enabled}
	if is_instance_valid(wall): wall.queue_free()
	arm.queue_free()
	hull.queue_free()
	await process_frame
	return measured

func _run() -> void:
	if PhysicsServer3D.get_class() != "RapierPhysicsServer3D":
		push_error("Rapier required")
		quit(1)
		return
	var struck := await trial(true, 1.1, 0.31)
	var faster := await trial(true, 6.8, 1.25)
	var whiff := await trial(false, 6.8, 1.25)
	check(struck.pad_impulse_ns > 0.5 and "loaded" in struck.phases, "native pad impact engages the transmission")
	check(struck.travel_m > 0.001 and struck.travel_m <= 0.48, "native contact twists into bounded extra extension")
	check(struck.structurally_enabled and faster.structurally_enabled, "impacts stay within structural bounds")
	check(faster.travel_m > struck.travel_m and faster.travel_m <= 0.48, "faster native impact delivers more bounded travel")
	check(whiff.travel_m == 0.0 and not "loaded" in whiff.phases, "physical whiff does not load the rack")
	print("ASTROMECHA_CONTACT_RACK_NATIVE_RESULT ", JSON.stringify({"checks":checks,"failures":failures,"struck":struck,"faster":faster,"whiff":whiff,
		"backend":PhysicsServer3D.get_class(),"engine":Engine.get_version_info().string}))
	quit(0 if failures == 0 else 1)
