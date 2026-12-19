extends SceneTree
func _initialize():call_deferred("run")
func run():
    var lab=load("res://lab.gd").new()
    lab.folder=OS.get_environment("LIVS_PROFILE_TEST")
    assert(not lab.folder.is_empty() and lab.folder.ends_with("/capture"))
    root.add_child(lab)
    lab.profile=lab.folder.path_join('temporary.json')
    for version in [2,3,2.5,4,"3",null]:
        var data=lab.config().duplicate(true)
        data.schema=version
        data.models[0]={"Skull":.75,"UpperArm":-.5}
        data.view=3
        var decoded=JSON.parse_string(JSON.stringify(data))
        print("version ",version," type ",typeof(decoded.schema)," valid ",lab.valid(decoded))
        assert(lab.valid(decoded)==(typeof(version)==TYPE_INT and version in [2,3]))
        if not lab.valid(decoded):continue
        var file=FileAccess.open(lab.profile,FileAccess.WRITE)
        file.store_string(JSON.stringify(data))
        file.close()
        assert(lab.restore())
        print("view ",lab.view," depth ",lab.people[0].val("SkullDepth"))
        assert(lab.view==3 and lab.people[0].val("SkullDepth")==(.75 if version==2 else 0.))
    quit()
