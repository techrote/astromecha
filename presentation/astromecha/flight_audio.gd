extends AudioStreamPlayer
## Small procedural machinery bed driven by delivered thrust, not keyboard state.
## No third-party audio assets. The impact pulse follows the mounted tool event.

var master_level: float = 0.65
var _main_output: float = 0.0
var _rcs_output: float = 0.0
var _shot_envelope: float = 0.0
var _shot_heavy: bool = true
var _phase: float = 0.0
var _noise_filtered: float = 0.0
var _rng := RandomNumberGenerator.new()
var _playback: AudioStreamGeneratorPlayback
var _sample_rate: float = 22050.0

func _ready() -> void:
	name = "ProceduralMachineryAudio"
	_rng.seed = 614
	var generator := AudioStreamGenerator.new()
	generator.mix_rate = _sample_rate
	generator.buffer_length = 0.12
	stream = generator
	volume_db = -15.0
	if DisplayServer.get_name() != "headless":
		play()
		_playback = get_stream_playback() as AudioStreamGeneratorPlayback

func update_thrust(telemetry: Dictionary) -> void:
	var main_sum: float = 0.0
	var main_count: int = 0
	var rcs_sum: float = 0.0
	var rcs_count: int = 0
	for jet in telemetry.get("thrusters", []):
		var output: float = clampf(float(jet.get("output", jet.get("actual_output", jet.get("throttle", 0.0)))), 0.0, 1.0)
		if str(jet.get("group", "")) == "main":
			main_sum += output
			main_count += 1
		else:
			rcs_sum += output
			rcs_count += 1
	_main_output = main_sum / maxf(1.0, float(main_count))
	_rcs_output = rcs_sum / maxf(1.0, float(rcs_count))

func trigger_shot(heavy: bool) -> void:
	_shot_envelope = 1.0
	_shot_heavy = heavy

func _exit_tree() -> void:
	stop()
	_playback = null
	stream = null

func _process(_delta: float) -> void:
	if _playback == null:
		return
	var count: int = mini(_playback.get_frames_available(), 4096)
	if count <= 0:
		return
	var samples := PackedVector2Array()
	samples.resize(count)
	var frequency: float = 37.0 + _main_output * 16.0
	for index in range(count):
		_phase = fmod(_phase + TAU * frequency / _sample_rate, TAU)
		var noise: float = _rng.randf_range(-1.0, 1.0)
		_noise_filtered = lerpf(_noise_filtered, noise, 0.075)
		var machinery: float = (sin(_phase) * 0.16 + sin(_phase * 2.0) * 0.07 + _noise_filtered * 0.78) * _main_output
		var jets: float = noise * minf(0.12, _rcs_output * 0.25)
		var pulse: float = (sin(_phase * (1.7 if _shot_heavy else 5.0)) * 0.5 + noise * 0.45) * _shot_envelope
		_shot_envelope = maxf(0.0, _shot_envelope - (2.4 if _shot_heavy else 9.0) / _sample_rate)
		var sample: float = clampf((machinery + jets + pulse) * master_level, -0.85, 0.85)
		samples[index] = Vector2(sample, sample)
	_playback.push_buffer(samples)

# Explicit research isolation: stop synthesis rather than merely muting its output.
func set_lab_synthesis_enabled(enabled: bool) -> void:
	if not enabled:
		set_process(false)
		stop()
		_playback = null
	elif DisplayServer.get_name() != "headless":
		if not playing:
			play()
		_playback = get_stream_playback() as AudioStreamGeneratorPlayback
		set_process(true)
