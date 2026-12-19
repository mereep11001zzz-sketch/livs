extends SceneTree
const Actor=preload("res://actor.gd")
func _initialize():call_deferred("test")
func test():
    var cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=2.25
    root.add_child(cam)
    cam.position=Vector3(0,0,2)
    cam.make_current()
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("050505")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color.WHITE
    env.ambient_light_energy=.95
    cam.environment=env
    var obj=MeshInstance3D.new()
    var mesh=QuadMesh.new()
    mesh.size=Vector2(4,2)
    obj.mesh=mesh
    root.add_child(obj)
    var texture=Image.create(640,128,false,Image.FORMAT_RGBA8)
    for i in 5:texture.fill_rect(Rect2i(i*128,0,128,128),Color(1,1,1,i*.25))
    var tex=ImageTexture.create_from_image(texture)
    for i in 3:
        var mat=Actor.gloss(i).duplicate()
        mat.set_shader_parameter("fibers",tex)
        obj.material_override=mat
        for n in 3:await RenderingServer.frame_post_draw
        var path=OS.get_environment("LIVS_COVERAGE")
        root.get_texture().get_image().save_png(path.path_join("mode"+str(i)+".png"))
    quit()
