extends Node
## Real viewport buttons, native body intersection and normal shot receipt.
const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")
const ROCK = preload("res://gameplay/astromecha/world/asteroid_body.gd")
var app: Node3D
var rig: Node3D
var checks := 0
var failures: Array[String] = []
func run(existing: Node3D) -> void:
	app = existing
	exercise.call_deferred()
func ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame
func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame
func click(at: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	get_tree().root.push_input(motion, true)
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = at
		event.global_position = at
		event.button_index = MOUSE_BUTTON_LEFT
		event.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0
		event.pressed = pressed
		get_tree().root.push_input(event, true)
func push(id: String) -> void:
	var button: Button = rig.mouse_flight_panel.buttons[id]
	click(button.get_global_rect().get_center())
func aim(point: Vector3) -> void:
	var camera: Camera3D = rig.get_camera()
	click(camera.unproject_position(point))
func expect(ok: bool, label: String, receipt: Variant = null) -> void:
	checks += 1
	if not ok:
		failures.append(label)
	print("FRAGMENT_TIMING ", "PASS " if ok else "FAIL ", label, " ", receipt)
func fixture(where: Vector3, velocity: Vector3) -> RigidBody3D:
	app.request_arm_lab("fragment")
	await ticks(25)
	rig = app.rig
	var target: RigidBody3D = app.arm_course_target
	target.position = where
	target.linear_velocity = velocity
	target.angular_velocity = Vector3.ZERO
	rig._mouse_panel_set_enabled(true)
	await frames(8)
	push("arm")
	aim(target.global_position)
	await ticks(2)
	push("rope_hook")
	await ticks(3)
	return target
func add_blocker(where: Vector3) -> void:
	var rock: RigidBody3D = ROCK.new()
	rock.configure(GEOMETRY.make_cells(1487, Vector3(2.8, 2.6, 2.5), 8), 1400.0, "timing_foreign_rock", Color.GRAY)
	rock.position = where
	rock.basis = rock.principal_to_hull
	app.field.add_child(rock)
	app.field.bodies.append(rock)
func exercise() -> void:
	await ticks(12)
	expect(app.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "native backend")
	var target := await fixture(Vector3(-2.0, 0.0, -15.0), Vector3(2.0, 0.0, 0.0))
	var body_id := target.get_instance_id()
	expect(app.harpoon.snapshot().attached and int(app.harpoon.snapshot().target_id) == body_id, "raw viewport Hook attaches to live detached piece")
	expect(rig._ghost_lead.projected_marker() == null and not rig._ghost_lead_enabled, "ghost marker off by default")
	var aim_before_ghost: Vector2 = rig._aim_screen()
	push("ghost_lead")
	await ticks(12)
	var ghost: Variant = rig._ghost_lead.projected_marker()
	expect(ghost is Vector2 and rig._ghost_lead_enabled and aim_before_ghost.is_equal_approx(rig._aim_screen()) and rig.tool.shots_fired == 0 and not rig.tool.timing_is_armed(), "moving detached chunk gets visual-only projected lead", ghost)
	push("ghost_lead")
	await ticks(3)
	expect(rig._ghost_lead.projected_marker() == null and not rig._ghost_lead_enabled, "ghost toggle off clears immediately")
	aim(target.global_position + Vector3(2.5, 0.0, 0.0))
	await ticks(2)
	var held: Vector2 = rig._aim_screen()
	push("time_shot")
	await ticks(2)
	var order: Dictionary = rig.tool.timing_snapshot()
	expect(order.armed and str(order.waiting_for) == "CROSSING" and held.is_equal_approx(rig._aim_screen()), "Time button preserves fixed nominated cursor")
	push("rope_hook")
	await ticks(10)
	order = rig.tool.timing_snapshot()
	expect(order.armed and order.released and float(order.seconds) < 2.5, "deliberate Drop retains only exact chunk for short coast")
	await ticks(120)
	var receipt: Dictionary = rig.tool.last_receipt
	expect(rig.tool.timing_snapshot().reason == "HIT" and not rig.tool.timing_is_armed() and rig.tool.shots_fired == 1 and bool(receipt.get("timing_assist")) and int(receipt.get("timing_target_id", 0)) == body_id and (receipt.get("shooter_recoil_ns", Vector3.ZERO) as Vector3).length() > 1000.0, "one native tool hit with real recoil on exact crossing chunk", {"shot": receipt.get("shot_id"), "impact": receipt.get("asteroid_id"), "detached": receipt.get("detached_count"), "held": held})
	await ticks(120)
	expect(rig.tool.shots_fired == 1 and held.is_equal_approx(rig._aim_screen()), "no repeat or autonomous aim")
	target = await fixture(Vector3(0.0, 0.0, -16.0), Vector3.ZERO)
	var camera: Camera3D = rig.get_camera()
	var direction := (target.global_position - camera.global_position).normalized()
	add_blocker(target.global_position + direction * 9.0)
	await ticks(3)
	push("time_shot")
	await ticks(3)
	expect(rig.tool.shots_fired == 0 and rig.tool.timing_snapshot().reason == "OTHER BODY BEHIND", "native separate body behind chunk cancels instead of firing", rig.tool.timing_snapshot())
	target = await fixture(Vector3(0.0, 0.0, -16.0), Vector3.ZERO)
	camera = rig.get_camera()
	direction = (target.global_position - camera.global_position).normalized()
	add_blocker(target.global_position - direction * 9.0)
	await ticks(3)
	push("time_shot")
	await ticks(3)
	expect(rig.tool.shots_fired == 0 and rig.tool.timing_snapshot().reason == "OTHER BODY ON LINE", "native body in front cancels instead of firing", rig.tool.timing_snapshot())
	target = await fixture(Vector3(25.0, 0.0, -10.0), Vector3.ZERO)
	push("time_shot")
	await ticks(5)
	expect(rig.tool.timing_is_armed() and rig.tool.aim_limited and rig.tool.timing_snapshot().waiting_for == "NORMAL ARC" and rig.tool.shots_fired == 0, "normal mount arc holds even on visible chunk", rig.tool.timing_snapshot())
	await ticks(500)
	expect(not rig.tool.timing_is_armed() and rig.tool.timing_snapshot().reason == "EXPIRED" and rig.tool.shots_fired == 0, "out of arc remains unfired until expiration", rig.tool.timing_snapshot())
	target = await fixture(Vector3(-2.0, 0.0, -15.0), Vector3(2.0, 0.0, 0.0))
	aim(target.global_position + Vector3(2.5, 0.0, 0.0))
	await ticks(2)
	push("time_shot")
	await ticks(2)
	expect(rig.tool.timing_is_armed(), "Cut control arm starts ready")
	push("cut")
	await ticks(120)
	expect(not rig.tool.timing_is_armed() and rig.tool.timing_snapshot().reason == "SAFE" and rig.tool.shots_fired == 0, "ordinary Cut prevents pending crossing shot", rig.tool.timing_snapshot())
	target = await fixture(Vector3(0.0, 0.0, -16.0), Vector3.ZERO)
	aim(target.global_position + Vector3(4.0, 0.0, 0.0))
	await ticks(2)
	push("time_shot")
	await ticks(2)
	push("rope_hook")
	await ticks(165)
	expect(not rig.tool.timing_is_armed() and rig.tool.timing_snapshot().reason == "EXPIRED" and rig.tool.timing_snapshot().released and rig.tool.shots_fired == 0, "unfulfilled deliberate Drop expires before normal eight seconds")
	target = await fixture(Vector3(0.0, 0.0, -16.0), Vector3.ZERO)
	aim(target.global_position + Vector3(4.0, 0.0, 0.0))
	await ticks(2)
	push("time_shot")
	await ticks(3)
	var removed: Array[int] = [int(app.harpoon.snapshot().cell_id)]
	target.remove_material_cells(removed)
	await ticks(4)
	expect(not rig.tool.timing_is_armed() and rig.tool.timing_snapshot().reason == "CHUNK CHANGED" and rig.tool.shots_fired == 0, "native shape mutation invalidates pending exact target")
	print("FRAGMENT_TIMING_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "completed": checks, "failed": failures.size(), "passed": checks - failures.size(), "failures": failures}))
	get_tree().quit(int(not failures.is_empty()))
