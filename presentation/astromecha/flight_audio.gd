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
var _web_rcs: AudioStreamPlayer
var _web_shot: AudioStreamPlayer
var _web_heavy: AudioStreamWAV
var _web_light: AudioStreamWAV
var web_shot_count: int = 0

func _ready() -> void:
	name = "ProceduralMachineryAudio"
	_rng.seed = 614
	if OS.has_feature("web"):
		_configure_web_samples()
		return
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
	if OS.has_feature("web") and is_instance_valid(_web_shot):
		_web_shot.stream = _web_heavy if heavy else _web_light
		_web_shot.volume_db = -15.0 + linear_to_db(maxf(master_level, 0.0001))
		_web_shot.play()
		web_shot_count += 1
		return
	_shot_envelope = 1.0
	_shot_heavy = heavy

func _exit_tree() -> void:
	stop()
	_playback = null
	stream = null

func _process(_delta: float) -> void:
	if OS.has_feature("web"):
		_update_web_samples()
		return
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

# Non-threaded Web cannot rely on the native streaming generator: the observed
# stream buffer filled once and never drained. Precompute the same machinery
# components as finite PCM, then use Godot's supported Web sample playback.
# Delivered actuator output still drives volume and pitch; no external assets.
func _web_sample(kind: String, seconds: float, looping: bool) -> AudioStreamWAV:
	var frames: int = int(_sample_rate * seconds)
	var data := PackedByteArray()
	data.resize(frames * 2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 614
	var filtered: float = 0.0
	for i in range(frames):
		var time: float = float(i) / _sample_rate
		var phase: float = TAU * 37.0 * time
		var noise: float = rng.randf_range(-1.0, 1.0)
		filtered = lerpf(filtered, noise, 0.075)
		var sample: float = 0.0
		match kind:
			"main":
				sample = sin(phase) * 0.16 + sin(phase * 2.0) * 0.07 + filtered * 0.78
			"rcs":
				sample = noise
			"heavy":
				sample = (sin(phase * 1.7) * 0.5 + noise * 0.45) * maxf(0.0, 1.0 - time * 2.4)
			"light":
				sample = (sin(phase * 5.0) * 0.5 + noise * 0.45) * maxf(0.0, 1.0 - time * 9.0)
		data.encode_s16(i * 2, int(round(clampf(sample, -0.85, 0.85) * 32767.0)))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = int(_sample_rate)
	wav.stereo = false
	wav.data = data
	if looping:
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = frames
	return wav

func _configure_web_samples() -> void:
	playback_type = AudioServer.PLAYBACK_TYPE_SAMPLE
	stream = _web_sample("main", 2.0, true)
	volume_db = -80.0
	_web_rcs = AudioStreamPlayer.new()
	_web_rcs.name = "WebRCS"
	_web_rcs.playback_type = AudioServer.PLAYBACK_TYPE_SAMPLE
	_web_rcs.stream = _web_sample("rcs", 1.0, true)
	_web_rcs.volume_db = -80.0
	add_child(_web_rcs)
	_web_shot = AudioStreamPlayer.new()
	_web_shot.name = "WebImpact"
	_web_shot.playback_type = AudioServer.PLAYBACK_TYPE_SAMPLE
	add_child(_web_shot)
	_web_heavy = _web_sample("heavy", 0.45, false)
	_web_light = _web_sample("light", 0.13, false)
	play()
	_web_rcs.play()

func _update_web_samples() -> void:
	if not is_instance_valid(_web_rcs) or not is_instance_valid(_web_shot):
		return
	if _web_rcs.stream_paused != stream_paused:
		_web_rcs.stream_paused = stream_paused
	if _web_shot.stream_paused != stream_paused:
		_web_shot.stream_paused = stream_paused
	volume_db = -15.0 + linear_to_db(maxf(master_level * _main_output, 0.0001))
	pitch_scale = 1.0 + _main_output * (16.0 / 37.0)
	_web_rcs.volume_db = -15.0 + linear_to_db(maxf(master_level * minf(0.12, _rcs_output * 0.25), 0.0001))
	_web_shot.volume_db = -15.0 + linear_to_db(maxf(master_level, 0.0001))
