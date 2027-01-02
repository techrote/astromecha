extends SceneTree
## Prescribed camera geometry with actual native articulated rigid bodies.
## This regression changes only presentation query membership, never gameplay
## forces, grip acceptance, contact masks or ordinary-input qualification.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
const ARM = preload("res://gameplay/astromecha/arms/physical_arm.gd")
var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void: _run.call_deferred()

func check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check": label, "pass": passed, "detail": detail})
	if not passed:
		failures += 1
		push_error(label + ": " + str(detail))

func body_at(world: Node3D, position: Vector3, layer: int) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.freeze = true
	body.collision_layer = layer
	body.collision_mask = 3
	body.position = position
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3.ONE
	shape.shape = box
	body.add_child(shape)
	world.add_child(body)
	return body

func _run() -> void:
	check("actual Rapier backend", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	var world := Node3D.new()
	root.add_child(world)
	var hull: RigidBody3D = body_at(world, Vector3.ZERO, 1)
	hull.mass = 12800.0
	hull.inertia = Vector3(53028.0, 59428.0, 65828.0)
	var arm = ARM.new()
	world.add_child(arm)
	check("actual finite physical arm configured", arm.configure(hull, {"generation": 7}))
	var view := Camera3D.new()
	world.add_child(view)
	view.current = true
	await physics_frame
	await physics_frame
	var controller = CAMERA.new()
	controller.initialize(view, hull)
	var space: PhysicsDirectSpaceState3D = hull.get_world_3d().direct_space_state
	var finish: Vector3 = arm.upper.global_position * 4.0
	var initial_mask: int = arm.upper.collision_mask
	var initial_velocity: Vector3 = arm.upper.linear_velocity
	var old_fraction: float = controller._sweep_fraction(space, hull.global_position, finish)
	check("unfiltered own articulated link reproduces camera obstruction", old_fraction < 0.99, old_fraction)
	controller.set_owned_assembly_bodies(arm.get_bodies())
	var own_fraction: float = controller._sweep_fraction(space, hull.global_position, finish)
	check("all three own links are explicit query exclusions", controller.get_observation().owned_assembly_query_exclusion_count == 3)
	check("own assembly no longer pulls the camera inside its hull", own_fraction > 0.99999, own_fraction)
	check("camera query leaves native physical state and mask unchanged", arm.upper.collision_mask == initial_mask and arm.upper.linear_velocity == initial_velocity)
	for layer: int in [1, 2]:
		var blocker: RigidBody3D = body_at(world, finish * 0.8, layer)
		await physics_frame
		await physics_frame
		var blocked_fraction: float = controller._sweep_fraction(space, hull.global_position, finish)
		check("independent layer %d body still obstructs camera" % layer, blocked_fraction < 0.99, blocked_fraction)
		blocker.queue_free()
		await physics_frame
		await physics_frame
	var next_hull: RigidBody3D = body_at(world, Vector3(30, 0, 0), 1)
	controller.initialize(view, next_hull)
	check("new craft initialization clears previous assembly generation", controller.get_observation().owned_assembly_query_exclusion_count == 0)
	check("previous craft arm remains an independent obstacle", controller._sweep_fraction(space, hull.global_position, finish) < 0.99)
	var temporary_link: RigidBody3D = body_at(world, Vector3(40, 0, 0), 1)
	controller.set_owned_assembly_bodies([temporary_link])
	temporary_link.queue_free()
	await physics_frame
	await physics_frame
	controller._refresh_owned_collision_exclusions()
	check("freed owned bodies cannot retain stale RID exclusions", controller.get_observation().owned_assembly_query_exclusion_count == 0)
	print("ASTROMECHA_CAMERA_OWNED_ASSEMBLY_RESULT " + JSON.stringify({"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures, "scope": "actual Rapier camera casts across finite physical arm; prescribed presentation fixture, separate from ordinary browser gameplay"}))
	world.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)
