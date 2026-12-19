extends SceneTree
func _initialize():call_deferred("go")
func go():
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.armed=true
    await lab.groom_suite()
    quit()
