extends SceneTree
func _initialize():
    call_deferred("go")

func go():
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.armed=true
    lab.neutral()
    lab.pair=true
    lab.who=0
    lab.hair_id=[0,0]
    lab.alpha=3
    lab.wardrobe()
    lab.tap(KEY_F6)
    lab.zoom=.86
    lab.orbit=-.08
    for style in [1,2,3]:
        lab.both(KEY_Y)
        await process_frame
        await RenderingServer.frame_post_draw
        var path=lab.folder.path_join("flow-%d.png"%style)
        assert(root.get_texture().get_image().save_png(path)==OK)
    lab.command(KEY_ESCAPE)
