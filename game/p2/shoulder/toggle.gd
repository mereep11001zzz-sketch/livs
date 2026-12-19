extends SceneTree
func _initialize():call_deferred("run")
func run():
    assert(OS.get_environment("LIVS_P2_CAPTURE")!="")
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.set_process(false)
    for tag in ["M","F"]:
        var a=lab.people[lab.who]
        assert(a.sex==tag)
        lab.tap(KEY_S)
        lab.tap(KEY_M)
        lab.tap(KEY_R)
        for j in 12:lab._process(1./30.)
        assert(lab.shoulder.visible and lab.shoulder.lines.size()>200)
        for k in 4:
            lab.tap(KEY_L)
            lab._process(1./30.)
            assert(a.layer==(k+1)%4)
        print(tag," raised ",lab.shoulder.metrics)
        lab.tap(KEY_G)
        lab.tap(KEY_S)
        for i in 30:lab._process(1./30.)
        assert(lab.grasp==2 and lab.shoulder.visible)
        lab.tap(KEY_K)
        for j in 26:lab._process(1./30.)
        print(tag," carry ",lab.shoulder.metrics)
        lab.tap(KEY_G)
        for j in 30:lab._process(1./30.)
        assert(lab.grasp==4)
        lab.tap(KEY_G)
        lab.tap(KEY_TAB)
    quit()
