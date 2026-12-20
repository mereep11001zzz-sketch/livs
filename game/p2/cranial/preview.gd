extends SceneTree
# Diagnostic captures from the source project, not the release executable.
func _initialize():call_deferred("go")
func go():
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.armed=true
    lab.neutral()
    lab.tap(KEY_F6)
    for entry in [["skin",0.,0],["bone",0.,1],["profile",PI/2,1],["back",PI,1],["oblique",.68,1],["muscle",.68,2],["support",.68,3],["surface",.68,0]]:
        if lab.layer!=entry[2]:lab.tap(KEY_L)
        lab.orbit=entry[1]-.08
        for j in 5:await process_frame
        await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_jpg(lab.folder.path_join(entry[0]+".jpg"),.96)
    lab.command(KEY_ESCAPE)
