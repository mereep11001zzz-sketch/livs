extends RefCounted
const MIX={"FootWidth":.5,"Instep":.75,"Toes":.25,"ToePad":-.75,"Heel":-.75,"Ankle":.5}
const VARIANT={"FootWidth":-.25,"Instep":-.75,"Toes":.5,"ToePad":.25,"Heel":.75,"Ankle":-.5}
var lists={}

func capture(lab,event):
    var path=lab.folder.path_join("%04d.surface"%event.n)
    var f=FileAccess.open(path,FileAccess.WRITE)
    var stride=lab.stride
    event.step={"phase":stride.phase,"side":stride.side,"support":[stride.planted(1),stride.planted(-1)],"travel":stride.travel,"state":stride.state}
    event.feet=[]
    event.camera=lab.plantar.angle_id
    for i in 2:
        var a=lab.people[i]
        var lod=int(a.far_view)
        var tag=a.sex+str(lod)
        if not lists.has(tag):
            var ids=PackedInt32Array()
            var src=a.library[a.sex][lod+1][0][0]
            for j in src.size():
                if src[j].y<.230:ids.append(j)
            lists[tag]=ids
        var tr=a.transforms()
        var v=PackedVector3Array()
        for j in lists[tag]:v.append(a.to_global(a.deform(j,tr)))
        f.store_buffer(v.to_byte_array())
        var matrices=PackedVector3Array()
        for name in ["FootL","FootR","ShinL","ShinR"]:
            var world=a.global_transform*tr[a.rig.find_bone(name)]
            matrices.append_array([world.basis.x,world.basis.y,world.basis.z,world.origin])
        f.store_buffer(matrices.to_byte_array())
        var item={"heel_ball":a.region_height.duplicate(),"count":v.size(),"camera_shift":lab.triple(lab.plantar.origin[i])}
        event.feet.append(item)
        # The internal arrays are rigid to FootL/R. Record their actual
        # edited vertices once per shape for a comparison with the bake.
        if lab.layer==3:
            var raw=PackedVector3Array()
            for k in [2,3,4]:
                var kind=["Structure","Muscle","Support"][k-2]
                var data=a.meshes[k].mesh.surface_get_arrays(0)[0]
                for part in a.meta.foot_paths[kind]:
                    raw.append_array(data.slice(int(part[2]),int(part[3])))
            f.store_buffer(raw.to_byte_array())
            item.internal=raw.size()
    f.close()
    event.surface_sha256=FileAccess.get_sha256(path)

func sample(lab):
    lab.who=0
    lab.pair=true
    lab.tap(KEY_5)
    for camera in ["medial","sole","dorsal"]:
        for layer in ["skin","bones","flexors","pads"]:
            await lab.record(camera+"-"+layer,17)
            lab.tap(KEY_L)
        lab.tap(KEY_T)
    lab.drag()
    await lab.record("orbit",8)
    lab.tap(KEY_SPACE)
    for lod in ["near","far"]:
        for i in 2:
            var settings=MIX if i==0 else VARIANT
            for key in settings:lab.change(key,settings[key])
            lab.tap(KEY_TAB)
        await lab.record(lod+"-edit",10)
        for i in 3:lab.tap(KEY_L)
        await lab.record(lod+"-pads",10)
        lab.tap(KEY_L)
        lab.tap(KEY_C)
        await lab.record(lod+"-squat",19)
        lab.tap(KEY_C)
        await lab.record(lod+"-recover",14)
        lab.tap(KEY_W)
        await lab.record(lod+"-walk",59)
        lab.tap(KEY_W)
        await lab.record(lod+"-stand",35)
        lab.tap(KEY_N)
    lab.tap(KEY_C)
    await lab.record("closing",10)
    lab.tap(KEY_F10)
    await lab.record("saved",5)
