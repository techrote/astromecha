extends Node
## Cumulative native physical coupling through the normal keyboard adapter.
## The explicit course constructs initial conditions. Headless mouse projection
## uses the same documented adapter as existing native probes; browser capture
## and continuous ordinary-input footage are separate mandatory evidence.
const SERIAL = preload("res://scenes/astromecha/lab_observer.gd")
var app: Node3D
var checks: Array[Dictionary] = []
var failures: int = 0
var metrics: Dictionary = {}
var samples: Array[Dictionary] = []
var phase: String = "startup"
var tick_count: int = 0
var report_path: String = ""

func run(application: Node3D) -> void:
    app = application
    for argument: String in OS.get_cmdline_user_args():
        if argument.begins_with("--report="):
            report_path = argument.trim_prefix("--report=")
    _exercise.call_deferred()

func check(label: String, passed: bool, measured: Variant = null) -> void:
    print("DIAG_CHECK ", tick_count, " ", label, " ", passed)
    checks.append({"case": label, "pass": passed, "measured": SERIAL.serial_mechanics(measured)})
    if not passed:
        failures += 1
        push_error("ASTROMECHA_ESDF_ARTICULATION " + label + " / " + str(measured))

func key(code: Key, down: bool) -> void:
    var event := InputEventKey.new()
    event.keycode = code
    event.physical_keycode = code
    event.pressed = down
    Input.parse_input_event(event)
    Input.flush_buffered_events()

func tap(code: Key) -> void:
    key(code, true)
    key(code, false)

func ticks(count: int) -> void:
    for _index in range(count):
        await get_tree().physics_frame
        tick_count += 1
        if tick_count % 30 == 0 and is_instance_valid(app) and is_instance_valid(app.ship):
            samples.append({"tick": Engine.get_physics_frames(), "test_tick": tick_count, "phase": phase,
                "position_m": SERIAL.serial_mechanics(app.ship.global_position),
                "velocity_m_s": SERIAL.serial_mechanics(app.ship.linear_velocity),
                "propulsion": SERIAL.serial_mechanics(app.rig.get_propulsion_observation()),
                "mechanics": SERIAL.serial_mechanics(app.get_arm_physics_observation())})

func aim(point: Vector3) -> void:
    var camera: Camera3D = app.rig.get_camera()
    var desired: Vector2 = camera.unproject_position(point)
    app.rig._accumulate_mouse_motion((desired - app.rig._aim_screen()) / float(app.rig.settings.mouse_sensitivity))

func throttle(value: float) -> void:
    var increasing: bool = float(app.rig.engine_management.setpoint) < value
    var code: Key = KEY_E if increasing else KEY_D
    key(code, true)
    for _index in range(240):
        await ticks(1)
        if (increasing and float(app.rig.engine_management.setpoint) >= value) or (not increasing and float(app.rig.engine_management.setpoint) <= value):
            break
    key(code, false)
    await ticks(6)
    if float(app.rig.engine_management.setpoint) < 0.008:
        tap(KEY_E)
        await ticks(3)

func _exercise() -> void:
    check("authenticated Rapier3D", PhysicsServer3D.get_class() == "RapierPhysicsServer3D" and str(PhysicsServer3D.call("get_version")) == "0.36.1")
    await ticks(12)
    check("ordinary ESDF starts Acro with installed physical arm", app.rig.settings.control_preset == "esdf" and app.rig.mode == "acro" and app.physical_arms.size() == 1)
    check("ordinary heavy assembly reserves link mass", absf(app.ship.mass - 12800.0) < 0.01 and absf(float(app.physical_arms[0].assembly_snapshot().total_mass_kg) - 14000.0) < 0.01)
    phase = "focus_input_admission"
    tap(KEY_U)
    await ticks(3)
    app.rig.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
    app.arm_controls.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
    key(KEY_S, true)
    await ticks(3)
    var guarded_sequence: int = app.arm_controls.request_sequence
    key(KEY_I, true)
    await ticks(6)
    key(KEY_I, false)
    tap(KEY_O)
    await ticks(6)
    check("unarmed flight rejects fresh arm reach and grip acquisition", not app.rig._input_armed and app.physical_arms[0].state == "stowed" and app.arm_controls.request_sequence == guarded_sequence and app.physical_grips[0].acquisition_count == 0)
    key(KEY_S, false)
    await ticks(6)
    check("focus recovery does not replay blocked arm commands", app.rig._input_armed and app.physical_arms[0].state == "stowed" and app.arm_controls.request_sequence == guarded_sequence)
    # Explicit fixture entry is distinguishable from subsequent physical travel.
    var initial_generation: int = app.spawn_generation
    app.request_arm_lab("transit")
    await ticks(60)
    var course_generation: int = app.spawn_generation
    check("explicit transit initial condition creates one fresh generation", course_generation == initial_generation + 1 and str(app.arm_course.scenario) == "transit")
    check("ESDF course preserves Acro and real stowed machinery", app.rig.mode == "acro" and app.physical_arms[0].state == "stowed")
    phase = "main_travel"
    await throttle(0.05)
    tap(KEY_SHIFT)
    for _index in range(900):
        await ticks(1)
        if app.ship.linear_velocity.length() >= 0.8:
            break
    check("deliberate Shift main travel accelerates physical assembly", app.ship.linear_velocity.length() >= 0.8 and app.rig.engine_management.engaged)
    var braking_advisory: Dictionary = app.rig.get_propulsion_observation()
    var ideal_assembly_distance: float = app.ship.linear_velocity.length_squared() * 14000.0 / (2.0 * float(braking_advisory.available_main_force_n) * float(braking_advisory.setpoint))
    check("ideal ESDF braking advisory uses complete 14000 kg moving assembly rather than 12800 kg hull",
        absf(float(braking_advisory.get("braking_reference_mass_kg", 0.0)) - 14000.0) < 0.01
        and absf(app.ship.mass - 12800.0) < 0.01
        and absf(float(braking_advisory.ideal_burn_distance_m) - ideal_assembly_distance) <= maxf(0.00001, ideal_assembly_distance * 0.00001),
        {"reported_distance_m":braking_advisory.ideal_burn_distance_m,"expected_distance_m":ideal_assembly_distance,
         "reported_reference_mass_kg":braking_advisory.get("braking_reference_mass_kg", 0.0),"actual_hull_mass_kg":app.ship.mass})
    tap(KEY_SHIFT)
    await ticks(30)
    var burn_speed: float = app.ship.linear_velocity.length()
    var coast_start: Vector3 = app.ship.global_position
    await ticks(30)
    check("disengaged engine retains genuine transit momentum", not app.rig.engine_management.engaged and app.ship.global_position.distance_to(coast_start) > 0.2)
    phase = "retrograde_slew"
    key(KEY_X, true)
    for _index in range(1800):
        await ticks(1)
        if app.rig._retro_ready:
            break
    check("X physically turns articulated assembly to retrograde", app.rig._retro_ready and not app.rig.engine_management.engaged)
    if not app.rig._retro_ready:
        key(KEY_X, false)
        finish()
        return
    phase = "retrograde_main_burn"
    tap(KEY_SHIFT)
    await ticks(3)
    check("retrograde main burn needs deliberate Shift", app.rig.engine_management.retrograde_burn)
    for _index in range(1800):
        await ticks(1)
        if not app.rig.engine_management.engaged:
            break
    await ticks(60)
    key(KEY_X, false)
    check("physical retrograde burn reduces assembly hull speed", app.ship.linear_velocity.length() < burn_speed * 0.5, {"before_m_s": burn_speed, "after_m_s": app.ship.linear_velocity.length()})
    check("low speed burn stays inhibited", not app.rig.engine_management.engaged and float(app.rig.get_propulsion_observation().actual_output) < 0.005)
    phase = "operating_attitude"
    aim(Vector3(0, 0, 0))
    key(KEY_Q, true)
    for _index in range(2400):
        await ticks(1)
        if app.rig._alignment_error < 0.02 and app.ship.angular_velocity.length() < 0.03:
            break
    key(KEY_Q, false)
    await ticks(120)
    check("explicit Q restores a contact operating direction", -app.ship.global_basis.z.dot(Vector3.FORWARD) > 0.90, -app.ship.global_basis.z)
    phase = "orient_port_arm"
    var roll_ready := false
    var roll_error := 0.0
    var roll_rate := 0.0
    for _roll_index in range(1900):
        var frame: Basis = app.ship.global_basis.orthonormalized()
        var deck_up := (Vector3.UP - frame.z * Vector3.UP.dot(frame.z)).normalized()
        roll_error = atan2(frame.z.dot(frame.y.cross(deck_up)), frame.y.dot(deck_up))
        roll_rate = app.ship.angular_velocity.dot(frame.z)
        if absf(roll_error) < 0.055 and absf(roll_rate) < 0.022:
            roll_ready = true
            break
        var demand := clampf(roll_error * 0.40, -0.16, 0.16) - roll_rate
        key(KEY_W, demand > 0.012)
        key(KEY_R, demand < -0.012)
        await ticks(1)
    key(KEY_W, false)
    key(KEY_R, false)
    metrics["port_arm_roll_alignment"] = {"ready":roll_ready,"roll_error_rad":roll_error,"roll_rate_rad_s":roll_rate}
    print("NATIVE_PORT_ORIENTATION ", JSON.stringify(metrics.port_arm_roll_alignment))
    check("ordinary W/R brings the port arm to the contact side without release propulsion", roll_ready and not app.rig.engine_management.engaged, metrics.port_arm_roll_alignment)
    if not roll_ready:
        finish()
        return
    phase = "reach_and_trim"
    tap(KEY_U)
    await ticks(3)
    aim(app.get_arm_course_observation().surface_world_m)
    tap(KEY_I)
    await ticks(120)
    check("ordinary I admits material-relative physical reach", app.arm_controls.snapshot().arms[0].reach_reference.tracking)
    var arm: Node3D = app.physical_arms[0]
    var grip: Node3D = app.physical_grips[0]
    var acquired: bool = false
    var contact_seen: bool = false
    for index in range(9000):
        await ticks(1)
        var observed: Dictionary = arm.snapshot()
        contact_seen = contact_seen or not (observed.first_force_bearing_contact_receipt as Dictionary).is_empty()
        if bool(grip.candidate.get("available", false)) and contact_seen:
            for code in [KEY_S, KEY_F, KEY_Z, KEY_SPACE]:
                key(code, false)
            # A candidate observed in Acro is not permission to grip later.
            # Enter Manual for the unpowered mechanical phase, advance one real
            # fixed tick so that mode/input admission is current, then require
            # the physical contact candidate to still exist before ordinary O.
            # If contact was transient, continue the same bounded approach; do
            # not convert stale evidence into a remote or synthetic acquisition.
            if app.rig.mode != "manual":
                tap(KEY_TAB) # Acro -> Manual.
                await ticks(1)
            if app.rig.mode != "manual" or not bool(grip.candidate.get("available", false)):
                continue
            tap(KEY_O)
            await ticks(6)
            acquired = grip.active
            break
        if index % 12 == 0:
            # All corrections are real finite lateral and vertical nozzles.
            # Keep residual cross-track speed below a small approach deadband.
            var local_velocity: Vector3 = app.ship.global_basis.transposed() * app.ship.linear_velocity
            key(KEY_S, local_velocity.x > 0.02)
            key(KEY_F, local_velocity.x < -0.02)
            key(KEY_Z, local_velocity.y > 0.02)
            key(KEY_SPACE, local_velocity.y < -0.02)
    for code in [KEY_S, KEY_F, KEY_Z, KEY_SPACE]:
        key(code, false)
    check("actual force-bearing native arm contact precedes grip", contact_seen)
    check("ordinary O acquires actual material-bearing grip", acquired, grip.snapshot())
    check("travel to contact does not reset the scene", app.spawn_generation == course_generation)
    if not acquired:
        finish()
        return
    var receipt: Dictionary = arm.snapshot().first_force_bearing_contact_receipt
    var contact_speed: float = (receipt.hull_native_at_observation.linear_velocity_m_s as Vector3).length()
    check("first force-bearing contact remains in low-speed hull envelope", contact_speed <= 0.25, contact_speed)
    var greatest_closing: float = 0.0
    var all_antecedents: bool = not (receipt.contacts as Array).is_empty()
    for contact: Dictionary in receipt.contacts:
        var antecedent: Dictionary = contact.get("previous_tick_estimate", {})
        all_antecedents = all_antecedents and bool(antecedent.get("available", false))
        greatest_closing = maxf(greatest_closing, float(antecedent.get("normal_closing_speed_m_s", INF)))
    check("native pre-contact material-point speed remains bounded", all_antecedents and greatest_closing <= 0.251, greatest_closing)
    phase = "grip_hold"
    await ticks(240)
    check("real grip remains held unpowered for four seconds", grip.active and not app.rig.engine_management.engaged)
    tap(KEY_SHIFT)
    await ticks(6)
    check("engagement attempt is visibly inhibited by actual grip", grip.active and not app.rig.engine_management.engaged and "GRIP" in app.rig.engine_management.inhibition)
    check("grip does not invoke hidden translation or rotation assistance", not bool(app.rig.last_command.translation_assist) and not bool(app.rig.last_command.rotation_assist) and not bool(app.rig.last_command.brake))
    phase = "mechanical_pull"
    var pull_start: Vector3 = app.ship.global_position
    key(KEY_BRACKETLEFT, true)
    await ticks(90)
    key(KEY_BRACKETLEFT, false)
    check("finite physical arm pull moves actual hull", app.ship.global_position.distance_to(pull_start) > 0.04 and grip.active)
    phase = "mechanical_push"
    key(KEY_BRACKETRIGHT, true)
    var outward: float = 0.0
    for _index in range(480):
        await ticks(1)
        outward = (app.ship.linear_velocity - app.arm_course_target.linear_velocity).dot(app.get_arm_course_observation().normal_world)
        if outward >= 0.06 or not grip.active:
            break
    key(KEY_BRACKETRIGHT, false)
    check("finite push establishes outward relative momentum before release", grip.active and outward >= 0.06, outward)
    phase = "release_clearance"
    tap(KEY_O)
    await ticks(6)
    check("ordinary O releases without engine re-engagement", not grip.active and not app.rig.engine_management.engaged)
    key(KEY_BRACKETLEFT, true)
    await ticks(120)
    key(KEY_BRACKETLEFT, false)
    phase = "free_coast"
    var clear_start: Dictionary = {}
    var clear_ticks: int = 0
    var maximum_momentum_change: float = 0.0
    for _index in range(900):
        await ticks(1)
        var assembly: Dictionary = app.get_arm_physics_observation().assembly
        var clear: bool = bool(assembly.native_contacts_observed) and int(assembly.environment_contact_count) == 0 and int(assembly.active_grips) == 0
        if not clear:
            clear_ticks = 0
            clear_start = {}
            maximum_momentum_change = 0.0
        else:
            if clear_ticks == 0:
                clear_start = assembly.duplicate(true)
            clear_ticks += 1
            maximum_momentum_change = maxf(maximum_momentum_change, (assembly.linear_momentum_ns as Vector3).distance_to(clear_start.linear_momentum_ns))
            if clear_ticks >= 181:
                break
    check("released assembly has continuously observed contact-free coast", clear_ticks >= 181)
    check("complete assembly conserves released coast momentum", maximum_momentum_change <= 0.5, maximum_momentum_change)
    check("release never silently re-engages main engine", not app.rig.engine_management.engaged and float(app.rig.last_command.main_throttle) == 0.0)
    phase = "reacquire_prepare"
    for _index in range(3):
        tap(KEY_TAB)
        await ticks(3)
    # Retract *before* orienting. Unpowered arm motion changes the actual
    # hull attitude; a pre-retraction alignment is not a valid approach.
    # Read the ordinary reach state rather than assuming an I-toggle parity.
    if arm.state != "stowed":
        tap(KEY_I)
    for _index in range(240):
        await ticks(1)
        if arm.state == "stowed" and app.ship.angular_velocity.length() < 0.03 and _index >= 60:
            break
    aim((app.get_arm_course_observation().surface_world_m as Vector3) + Vector3(3.05,0.25,0.0))
    key(KEY_Q,true)
    var reacquire_orientation_ready: bool = false
    for _index in range(1800):
        await ticks(1)
        if app.rig._alignment_error < 0.02 and app.ship.angular_velocity.length() < 0.03:
            reacquire_orientation_ready = true
            break
    key(KEY_Q,false)
    check("reacquisition establishes fresh low-rate attitude after physical retraction", reacquire_orientation_ready and arm.state == "stowed")
    # Reuse the ordinary roll controls to keep the port shoulder pointing
    # toward the material after the released assembly has rotated.
    var reacquire_roll_ready: bool = false
    for _index in range(1900):
        var frame: Basis = app.ship.global_basis.orthonormalized()
        var deck_up := (Vector3.UP - frame.z * Vector3.UP.dot(frame.z)).normalized()
        var error := atan2(frame.z.dot(frame.y.cross(deck_up)), frame.y.dot(deck_up))
        var rate: float = app.ship.angular_velocity.dot(frame.z)
        if absf(error) < 0.055 and absf(rate) < 0.022:
            reacquire_roll_ready = true
            break
        var demand: float = clampf(error * 0.40, -0.16, 0.16) - rate
        key(KEY_W, demand > 0.012)
        key(KEY_R, demand < -0.012)
        await ticks(1)
    key(KEY_W,false)
    key(KEY_R,false)
    check("reacquisition restores the port shoulder using ordinary roll before a fresh reach", reacquire_roll_ready)
    await throttle(0.025)
    aim(app.get_arm_course_observation().surface_world_m)
    tap(KEY_I)
    await ticks(12)
    check("fresh reacquisition reach is genuinely tracking material", app.arm_controls.snapshot().arms[0].reach_reference.tracking and arm.state != "stowed")
    phase = "reacquire_approach"
    var new_contact: bool = false
    var reacquired: bool = false
    var largest_reacquire_closing: float = 0.0
    var greatest_reacquire_hull_speed: float = 0.0
    var reacquire_antecedents_complete: bool = true
    for index in range(3600):
        await ticks(1)
        var current: Dictionary = arm.snapshot()
        for contact: Dictionary in current.contacts:
            if (contact.impulse_ns as Vector3).length() > 0.000001:
                new_contact = true
                greatest_reacquire_hull_speed = maxf(greatest_reacquire_hull_speed, app.ship.linear_velocity.length())
                reacquire_antecedents_complete = reacquire_antecedents_complete and bool(contact.get("previous_tick_estimate", {}).get("available", false))
                largest_reacquire_closing = maxf(largest_reacquire_closing, float(contact.get("previous_tick_estimate", {}).get("normal_closing_speed_m_s", 0.0)))
        if new_contact and grip.candidate.get("available", false):
            for code in [KEY_S,KEY_F,KEY_SPACE,KEY_Z]: key(code,false)
            if app.rig.engine_management.engaged: tap(KEY_SHIFT)
            await ticks(30)
            tap(KEY_TAB)
            await ticks(3)
            tap(KEY_O)
            await ticks(6)
            reacquired = grip.active
            break
        if index % 6 == 0:
            var course: Dictionary = app.get_arm_course_observation()
            var n: Vector3 = course.normal_world
            var error: Vector3 = (course.surface_world_m as Vector3) - arm.shoulder_world()
            var tangent: Vector3 = (error - n * error.dot(n)) * 0.08
            tangent = tangent.limit_length(0.08)
            var desired: Vector3 = (course.target_velocity_m_s as Vector3) + tangent - n * 0.12
            var change: Vector3 = app.ship.global_basis.transposed() * (desired - app.ship.linear_velocity)
            key(KEY_S,change.x < -0.022)
            key(KEY_F,change.x > 0.022)
            key(KEY_Z,change.y < -0.022)
            key(KEY_SPACE,change.y > 0.022)
            var closing: float = -(app.ship.linear_velocity - (course.target_velocity_m_s as Vector3)).dot(n)
            if app.rig.engine_management.engaged and (closing >= 0.105 or new_contact or app.ship.linear_velocity.length() >= 0.19):
                tap(KEY_SHIFT)
            elif not app.rig.engine_management.engaged and closing < 0.055 and not new_contact:
                tap(KEY_SHIFT)
    for code in [KEY_S,KEY_F,KEY_SPACE,KEY_Z]: key(code,false)
    if app.rig.engine_management.engaged: tap(KEY_SHIFT)
    check("fresh physical contact reacquires the same material body after separated coast", reacquired and new_contact and grip.acquisition_count >= 2, grip.snapshot())
    check("reacquisition preserves bounded native material-point closing speed", new_contact and reacquire_antecedents_complete and largest_reacquire_closing <= 0.251, largest_reacquire_closing)
    check("reacquisition preserves the low-speed hull envelope", new_contact and greatest_reacquire_hull_speed <= 0.25, greatest_reacquire_hull_speed)
    check("transit and reacquisition preserve the physical scene generation", app.spawn_generation == course_generation)
    metrics["reacquisition"] = {"antecedent_closing_m_s": largest_reacquire_closing,
        "hull_speed_m_s": greatest_reacquire_hull_speed, "grip": SERIAL.serial_mechanics(grip.snapshot())}
    phase = "explicit_release_while_unarmed"
    app.rig.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
    app.arm_controls.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
    key(KEY_S, true)
    key(KEY_O, true)
    await ticks(3)
    check("fresh explicit O release remains available while flight input is unarmed", not app.rig._input_armed and not grip.active and grip.last_reason == "operator")
    key(KEY_O, false)
    key(KEY_S, false)
    metrics["contact_receipt"] = SERIAL.serial_mechanics(receipt)
    metrics["assembly_coast_max_momentum_change_ns"] = maximum_momentum_change
    metrics["acquisition_count"] = grip.acquisition_count
    metrics["course_generation"] = course_generation
    metrics["final_generation"] = app.spawn_generation
    finish()

func finish() -> void:
    for code in [KEY_SHIFT, KEY_E, KEY_D, KEY_Q, KEY_X, KEY_S, KEY_F, KEY_Z, KEY_SPACE, KEY_BRACKETLEFT, KEY_BRACKETRIGHT]:
        key(code, false)
    var result := {"schema": 1, "backend": PhysicsServer3D.get_class(), "checks": checks,
        "failures": failures, "metrics": metrics, "simulation_ticks": tick_count,
        "is_exported": not OS.has_feature("editor"), "editor_feature": OS.has_feature("editor"),
        "template_feature": OS.has_feature("template"), "release_feature": OS.has_feature("release"),
        "debug_feature": OS.has_feature("debug"), "engine": Engine.get_version_info().string,
        "rapier_version": str(PhysicsServer3D.call("get_version")),
        "main_scene": str(ProjectSettings.get_setting("application/run/main_scene")),
        "execution_entry": "ordinary_application" if "--astromecha-cumulative-smoke" in OS.get_cmdline_user_args() else "source_script",
        "evidence": "native synthetic normal keyboard and headless mouse adapter; browser ordinary-input recording is separate"}
    if not report_path.is_empty():
        var file := FileAccess.open(report_path, FileAccess.WRITE)
        if file != null:
            file.store_string(JSON.stringify({"result": result, "samples": samples}))
        else:
            failures += 1
            result.failures = failures
    print("ASTROMECHA_ESDF_ARTICULATION_RESULT " + JSON.stringify(result))
    get_tree().quit(0 if failures == 0 else 1)

