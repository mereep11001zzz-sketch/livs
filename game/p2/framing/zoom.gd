extends SceneTree
func _initialize():call_deferred("go")
func go():
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.set_process(false)
    for tag in ["grip","arm","elbow"]:
        lab.neutral()
        lab.tap(KEY_G)
        for j in 30:lab._process(1./30.)
        if lab.grasp!=2:
            print("failed to hold")
            quit(1)
            return
        if tag!="grip":lab.tap(KEY_E)
        if tag=="elbow":lab.tap(KEY_D)
        for i in 4:lab.drag()
        lab._process(1./30.)
        var z=lab.zoom
        var size=lab.cam.size
        var orbit=lab.orbit
        lab.tap(KEY_G)
        for j in 30:lab._process(1./30.)
        var correct=absf(lab.cam.size-(2.44 if tag=="grip" else size))<.0001
        if lab.grasp!=4 or absf(lab.orbit-orbit)>.0001 or z>=1.:
            print("unexpected input")
            quit(1)
            return
        print(tag," camera_ok=",correct," before=",size," after=",lab.cam.size," zoom=",lab.zoom," orbit=",lab.orbit," piece=",lab.piece.position)
    quit()
