extends SceneTree
func _initialize():
	call_deferred("run")

func run():
	var src := ProjectSettings.globalize_path("res://../")
	var textures := {}
	var mips := {}
	for p in ["base","fracture-base","normal-gl","orm"]:
		var data := Image.load_from_file(src + "breccia-" + p + ".png")
		if data == null or data.get_size() != Vector2i(512,512):
			quit(2)
			return
		if data.generate_mipmaps(p == "normal-gl") != OK:
			quit(3)
			return
		mips[p] = data.get_mipmap_count()
		textures[p] = ImageTexture.create_from_image(data)
	for colour in ["base","fracture-base"]:
		var mat := StandardMaterial3D.new()
		mat.albedo_texture = textures[colour]
		mat.roughness = 1.0
		mat.roughness_texture = textures.orm
		mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		mat.metallic = 1.0
		mat.metallic_texture = textures.orm
		mat.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
		mat.normal_enabled = true
		mat.normal_texture = textures["normal-gl"]
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		assert(mat.albedo_texture.get_width() == 512 and mat.normal_texture.get_width() == 512)
	var fixtures = JSON.parse_string(FileAccess.get_file_as_string(src + "fixture.json"))
	var counts := {}
	for key in ["uncut","split"]:
		var count := 0
		for face in fixtures[key].faces:
			count += face.size() - 2
		counts[key] = count
	assert(counts.uncut == 38 and counts.split == 54)
	print(JSON.stringify({"generated_mipmaps_after_base":mips,"fixture_triangles":counts,"two_stock_materials_configured":true,"gpu_render_or_timing":false}))
	quit()
