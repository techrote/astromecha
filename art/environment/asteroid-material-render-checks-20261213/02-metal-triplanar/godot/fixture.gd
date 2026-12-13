extends Node3D

var checks: Array[Dictionary] = []

func tex(name: String, normal: bool = false) -> ImageTexture:
 var image := Image.load_from_file(ProjectSettings.globalize_path("res://../"+name))
 assert(image and image.get_width()==512 and image.get_height()==512,name)
 image.generate_mipmaps(normal)
 assert(image.has_mipmaps())
 checks.append({"map":name,"width":image.get_width(),"height":image.get_height(),"mipmaps":image.get_mipmap_count()})
 return ImageTexture.create_from_image(image)

func xyz(p: Array) -> Vector3:
 return Vector3(p[0],p[2],-p[1])

func mat(albedo: Texture2D,norm: Texture2D,orm: Texture2D) -> StandardMaterial3D:
 var m:=StandardMaterial3D.new()
 m.albedo_texture=albedo
 m.roughness_texture=orm
 m.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_GREEN
 m.normal_enabled=true
 m.normal_texture=norm
 m.normal_scale=1
 m.metallic=1.0
 m.metallic_texture=orm
 m.metallic_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_BLUE
 m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
 m.texture_repeat=true
 return m

func build(r: Dictionary, exterior: StandardMaterial3D, cut: StandardMaterial3D, x: float) -> MeshInstance3D:
 var m:=ArrayMesh.new()
 var ni=2 if r.has("cap_faces") else 1
 var cap: Array[int] = []
 for idx in r.get("cap_faces", []): cap.append(int(idx))
 for g in range(ni):
  var t:=SurfaceTool.new()
  t.begin(Mesh.PRIMITIVE_TRIANGLES)
  for j in range(r.faces.size()):
   var f:Array=r.faces[j]
   if (j in cap) != (g==1): continue
   var p=xyz(r.points[f[0]])
   var q=xyz(r.points[f[1]])
   var z=xyz(r.points[f[2]])
   var outward:Vector3=(q-p).cross(z-p).normalized()
   var lon=[abs(outward.x),abs(outward.z),abs(outward.y)]
   var k:int=lon.find(lon.max())
   var axes:Array=[0,1,2]
   axes.erase(k)
   for i in [f[0],f[2],f[1]]:
    var v:Array=r.points[i]
    t.set_normal(outward)
    t.set_uv(Vector2(v[axes[0]],-v[axes[1]])/1.5)
    t.add_vertex(xyz(v))
  t.generate_tangents()
  t.set_material(exterior if g==0 else cut)
  t.commit(m)
 var o:=MeshInstance3D.new()
 o.mesh=m
 add_child(o)
 o.position.x=x
 return o

func _ready() -> void:
 var al=tex("breccia-base.png")
 var fresh=tex("breccia-fracture-base.png")
 var normal=tex("breccia-normal-gl.png",true)
 var orm=tex("breccia-orm.png")
 var r:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://../fixture.json"))
 var ext=mat(al,normal,orm)
 var cut=mat(fresh,normal,orm)
 var a=build(r.uncut,ext,cut,-1.26)
 var b=build(r.split,ext,cut,1.27)
 assert(a.mesh.get_surface_count()==1 and b.mesh.get_surface_count()==2)
 print(JSON.stringify({"maps":checks,"exterior_triangles":r.uncut.faces.size(),"fractured_triangles":r.split.faces.size(),"fracture_face_triangles":r.split.cap_faces.size(),"stock_pbr_material":true,"tangent_uv_repeat_units":1.5}))
 var cam:=Camera3D.new()
 add_child(cam)
 cam.position=Vector3(0,3.3,7.6)
 cam.look_at(Vector3(0,.14,0))
 cam.projection=Camera3D.PROJECTION_ORTHOGONAL
 cam.size=5.35
 cam.current=true
 for p in [Vector3(-3.6,3.8,4.2),Vector3(0,1.5,4)]:
  var li:=OmniLight3D.new()
  add_child(li)
  li.position=p
  li.omni_range=16
  li.light_energy=9.0 if p.x else 1.3
 var w:=WorldEnvironment.new()
 w.environment=Environment.new()
 w.environment.background_mode=Environment.BG_COLOR
 w.environment.background_color=Color(.15,.17,.20)
 w.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
 w.environment.ambient_light_color=Color(.32,.37,.43)
 w.environment.ambient_light_energy=.12
 add_child(w)

