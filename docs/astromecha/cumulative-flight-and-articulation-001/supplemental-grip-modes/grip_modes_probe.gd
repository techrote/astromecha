extends "res://tests/astromecha/arms/cumulative_probe.gd"
## Separately hashed test overlay. Every original application/source file remains unchanged.
var audited_modes: bool = false
var mode_receipts: Array[Dictionary] = []
var supplemental_begin_check: int = -1

func ticks(count: int) -> void:
    await super.ticks(count)
    if not audited_modes and phase == "grip_hold" and count == 240:
        audited_modes = true
        supplemental_begin_check = checks.size()
        await _audit_actual_grip_modes()
        finish()

func _audit_actual_grip_modes() -> void:
    var grip: Node3D = app.physical_grips[0]
    var material_id: int = int(grip.snapshot().body_instance_id)
    var start_generation: int = app.spawn_generation
    phase = "supplemental_actual_grip_modes"
    for requested: String in ["assisted", "precision", "acro", "manual"]:
        tap(KEY_TAB)
        await super.ticks(6)
        var command: Dictionary = app.rig.last_command.duplicate(true)
        var settings: Dictionary = {"translation_assist":app.rig.settings.translation_assist,
            "rotation_assist":app.rig.settings.rotation_assist}
        var passive: Dictionary = app.ship.get_telemetry()
        check("supplemental ordinary Tab selects " + requested + " with its real assistance settings",
            app.rig.mode == requested and bool(settings.translation_assist) == (requested in ["assisted", "precision"])
            and bool(settings.rotation_assist) == (requested != "manual"), settings)
        check("supplemental " + requested + " real material grip suppresses passive propulsion commands",
            grip.active and int(grip.snapshot().body_instance_id) == material_id
            and not bool(command.translation_assist) and not bool(command.rotation_assist)
            and not bool(command.brake) and float(command.main_throttle) == 0.0,
            {"command":command,"grip":grip.snapshot()})
        check("supplemental " + requested + " actual passive delivered wrench is zero",
            (passive.delivered_force_n as Vector3).length() < 0.00001
            and (passive.delivered_torque_nm as Vector3).length() < 0.00001,
            {"force_n":passive.delivered_force_n,"torque_nm":passive.delivered_torque_nm})
        tap(KEY_SHIFT)
        await super.ticks(3)
        check("supplemental " + requested + " actual-grip main engagement is visibly inhibited",
            grip.active and not app.rig.engine_management.engaged
            and "GRIP" in app.rig.engine_management.inhibition
            and float(app.rig.get_propulsion_observation().actual_output) < 0.00001,
            app.rig.get_propulsion_observation())
        key(KEY_F, true)
        key(KEY_A, true)
        await super.ticks(3)
        var manual_command: Dictionary = app.rig.last_command.duplicate(true)
        var delivered: Dictionary = app.ship.get_telemetry()
        var finite: bool = true
        for nozzle: Dictionary in delivered.thrusters:
            finite = finite and is_finite(float(nozzle.output)) and float(nozzle.output) >= 0.0 and float(nozzle.output) <= 1.000001
        key(KEY_F, false)
        key(KEY_A, false)
        check("supplemental " + requested + " preserves deliberate finite lateral and yaw authority while gripped",
            grip.active and (manual_command.translation as Vector3).x > 0.5
            and (manual_command.rotation as Vector3).y > 0.5
            and (delivered.delivered_force_n as Vector3).length() > 0.01
            and (delivered.delivered_torque_nm as Vector3).length() > 0.01 and finite,
            {"command":manual_command,"delivered_force_n":delivered.delivered_force_n,
             "delivered_torque_nm":delivered.delivered_torque_nm,"thrusters_within_finite_output_bounds":finite})
        await super.ticks(60)
        mode_receipts.append({"mode":requested,"settings":settings,
            "passive_command":command,"passive_force_n":passive.delivered_force_n,
            "passive_torque_nm":passive.delivered_torque_nm,"ordinary_pulse_command":manual_command,
            "pulse_delivered_force_n":delivered.delivered_force_n,"pulse_delivered_torque_nm":delivered.delivered_torque_nm,
            "grip_after_pulse":grip.snapshot(),"main_after_pulse":app.rig.get_propulsion_observation(),
            "physics_tick":Engine.get_physics_frames()})
    check("supplemental mode cycle returns to Manual without resetting or losing actual grip",
        app.rig.mode == "manual" and app.spawn_generation == start_generation
        and grip.active and int(grip.snapshot().body_instance_id) == material_id
        and not app.rig.engine_management.engaged)

func finish() -> void:
    for code in [KEY_SHIFT, KEY_F, KEY_A, KEY_TAB]: key(code, false)
    var result := {"schema":1,"status":"PASS" if failures == 0 else "FAIL",
        "evidence":"supplemental native ordinary keyboard events with headless mouse adapter; authenticated application source unchanged; separate test overlay",
        "substitutes_for_production_qualification":false,
        "backend":PhysicsServer3D.get_class(),"engine":Engine.get_version_info().string,
        "rapier_version":str(PhysicsServer3D.call("get_version")),"is_exported":not OS.has_feature("editor"),
        "checks":checks,"failures":failures,"supplemental_begin_check":supplemental_begin_check,
        "supplemental_check_count":checks.size()-supplemental_begin_check if supplemental_begin_check >= 0 else 0,
        "mode_receipts":SERIAL.serial_mechanics(mode_receipts),"simulation_ticks":tick_count}
    if not report_path.is_empty():
        var file := FileAccess.open(report_path,FileAccess.WRITE)
        if file != null: file.store_string(JSON.stringify({"result":result,"samples":samples}))
    print("ASTROMECHA_SUPPLEMENTAL_GRIP_MODES_RESULT " + JSON.stringify(result))
    get_tree().quit(0 if failures == 0 else 1)
