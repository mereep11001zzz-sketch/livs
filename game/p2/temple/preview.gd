extends SceneTree
var lab
func _initialize():call_deferred("go")
func snap(tag):
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_jpg(lab.folder.path_join(tag+".jpg"),.96)
func go():
    lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.armed=true
    lab.neutral()
    lab.pair=true
    lab.who=0
    lab.hair_id=[0,0]
    lab.alpha=0
    lab.wardrobe()
    for a in lab.people:a.update_body({})
    lab.both(KEY_Y)
    for style in [2,3]:
        lab.both(KEY_Y)
        for lod in 2:
            var tag=str(style)+"-"+str(lod)
            lab.tap(KEY_O)
            lab.zoom=1.36
            await snap("crown-"+tag)
            lab.tap(KEY_F6)
            lab.zoom=.86
            for bearing in [0.,.86,1.56,3.14,-1.4]:
                lab.orbit=bearing-.08
                await snap("shape-"+tag+"-"+str(bearing))
            lab.tap(KEY_N)
    lab.command(KEY_ESCAPE)
