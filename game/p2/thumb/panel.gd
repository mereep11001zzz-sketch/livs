extends SceneTree
func _initialize():call_deferred('run')
func run():
    var panel=load("res://digit_panel.gd")
    load("res://digit_run.gd")
    for s in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(s)
        a.update_body({})
        var before=panel.thumb_bend(a)
        a.pose(0.,0.,0.,0.,1.,0.,0.,0.)
        print(s," ",before," ",panel.thumb_bend(a))
        assert(absf(before-panel.thumb_bend(a)-12.)<.005)
        a.free()

    await process_frame
    quit()
