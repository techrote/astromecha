extends SceneTree

func _initialize():
    for name in ["control", "quarter"]:
        var scene = load("res://" + name + ".glb").instantiate()
        var players = scene.find_children("*", "AnimationPlayer", true, false)
        assert(players.size() == 1)
        var p: AnimationPlayer = players[0]
        var a = p.get_animation("Bell_yaw_travel")
        assert(a != null)
        for i in a.get_track_count():
            var path = str(a.track_get_path(i))
            if a.track_get_type(i)==Animation.TYPE_ROTATION_3D and path.contains("Bell_yaw"):
                var keys = []
                for k in a.track_get_key_count(i):
                    var v = a.track_get_key_value(i,k)
                    keys.append([a.track_get_key_time(i,k),v.x,v.y,v.z,v.w])
                print(JSON.stringify({"asset":name,"duration":a.length,"track":path,"keys":keys}))
        scene.free()
    quit()

