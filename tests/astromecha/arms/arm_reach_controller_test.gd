extends SceneTree
## Intent/lifecycle fixture only: these checks are not physical articulation proof.
const CONTROLLER = preload("res://presentation/astromecha/arms/arm_controls.gd")

class ReferenceArm extends Node:
	var requested := Vector3.ZERO
	var stowed: bool = false
	var accepts: bool = true
	func set_target_world(value: Vector3) -> Dictionary:
		requested = value
		return {"accepted": accepts, "reason": "outside_forward_shoulder_envelope" if not accepts else "accepted"}
	func stow() -> void: stowed = true
	func set_extension_input(_value: float) -> void: pass
	func cancel_punch() -> void: pass

class MaterialBody extends Node3D:
	var generation: int = 0
	var supported: bool = true
	var material_offset := Transform3D.IDENTITY
	func hull_transform() -> Transform3D: return global_transform * material_offset
	func get_cell(id: int) -> Dictionary: return {"id": 7} if supported and id == 7 else {}
	func cell_for_shape(shape: int, _world: Vector3) -> int: return 7 if shape == 0 else -1

var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void: _run.call_deferred()

func check(label: String, passed: bool) -> void:
	checks.append({"check": label, "pass": passed})
	if not passed:
		failures += 1
		push_error(label)

func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var controller = CONTROLLER.new()
	world.add_child(controller)
	controller.set_physics_process(false)
	controller.set_process(false)
	var arm := ReferenceArm.new()
	world.add_child(arm)
	controller.arms.append(arm)
	var body := MaterialBody.new()
	world.add_child(body)
	body.position = Vector3(4, 2, -3)
	var local := Vector3(1, 0.5, 2)
	var point: Vector3 = body.hull_transform() * local
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	check("I captures material-local surface reference", (controller._reach_targets[0].material_point_m as Vector3).distance_to(local) < 0.00001)
	body.position = Vector3(-2, 3, 4)
	body.basis = Basis(Vector3.UP, PI / 2.0)
	controller._update_reach_targets()
	check("translating and rotating material updates only actuator reference", arm.requested.distance_to(body.hull_transform() * local) < 0.00001)
	# Simulate a changed principal body frame while the material frame is fixed.
	var material_before: Transform3D = body.hull_transform()
	body.global_transform = Transform3D(Basis(Vector3.FORWARD, 0.7), Vector3(6, -1, 2))
	body.material_offset = body.global_transform.affine_inverse() * material_before
	controller._update_reach_targets()
	check("material point survives a changed body/COM coordinate frame", arm.requested.distance_to(material_before * local) < 0.00001)
	body.generation += 1
	controller._update_reach_targets()
	check("material reconstruction retires unproven reach and requests finite stow", controller._reach_targets.is_empty() and arm.stowed)
	body.material_offset = Transform3D.IDENTITY
	point = body.hull_transform() * local
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	body.supported = false
	controller._update_reach_targets()
	check("removed supporting cell retires reach", controller._reach_targets.is_empty())
	body.supported = true
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	controller._on_grip_changed({"kind": "acquired", "reason": "grip_engaged"}, 0)
	check("grip acquisition hands reference authority to physical push/pull", controller._reach_targets.is_empty())
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	controller._on_grip_changed({"kind": "released", "reason": "operator"}, 0)
	check("release cannot restart stale assisted reach", controller._reach_targets.is_empty())
	controller._remember_reach_target(0, {"collider": body, "shape": -1}, point)
	check("invalid shape cannot invoke nearest-cell support fallback", controller._reach_targets.is_empty())
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	arm.accepts = false
	controller._update_reach_targets()
	check("mechanical reach refusal retires tracking", controller._reach_targets.is_empty())
	arm.accepts = true
	controller._remember_reach_target(0, {"collider": body, "shape": 0}, point)
	world.remove_child(body)
	controller._update_reach_targets()
	check("body removed from tree retires weak reference", controller._reach_targets.is_empty())
	body.free()
	print("ASTROMECHA_ARM_REACH_CONTROLLER_RESULT " + JSON.stringify({"suite": "arm_reach_controller", "checks": checks, "failures": failures,
		"backend_3d": PhysicsServer3D.get_class(), "engine": Engine.get_version_info().string,
		"scope": "analytical material-frame and lifecycle intent adapter; separate from physical and ordinary-input browser qualification"}))
	world.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)
