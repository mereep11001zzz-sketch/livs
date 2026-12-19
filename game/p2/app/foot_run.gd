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
    event.cadence=lab.cadence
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
        for trans in tr:
            var world=a.global_transform*trans
            matrices.append_array([world.basis.x,world.basis.y,world.basis.z,world.origin])
        f.store_buffer(matrices.to_byte_array())
        var item={"lift":a.toes.lift,"curl":a.toes.curl,"toe":a.toes.active,"heel_rise":a.toes.peak.duplicate(),"heel_ball":a.region_height.duplicate(),"count":v.size(),"camera_shift":lab.triple(lab.plantar.origin[i]) if lab.plantar.visible else [0,0,0]}
        event.feet.append(item)
        if lab.layer==3:
            var raw=PackedVector3Array()
            for k in [2,3,4]:
                var kind=["Structure","Muscle","Support"][k-2]
                var data=a.meshes[k].mesh.surface_get_arrays(0)[0]
                if k==4 and DisplayServer.get_name()!="headless":
                    var shapes=a.meshes[k].mesh.surface_get_blend_shape_arrays(0)
                    for j in 2:
                        var factor=a.meshes[k].get_blend_shape_value(6+j)
                        if factor<=0.:continue
                        for h in a.meta.foot_paths.Support:
                            if h[1]!=["L","R"][j]:continue
                            for x in range(int(h[2]),int(h[3])):
                                data[x]=data[x].lerp(shapes[6+j][0][x],factor)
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
    await lab.record("rest",12)
    for pose in ["lift","curl"]:
        var key=KEY_UP if pose=="lift" else KEY_DOWN
        lab.tap(key)
        await lab.record(pose,14)
        for part in ["bone","flexor","pad"]:
            lab.tap(KEY_L)
            await lab.record(pose+"-"+part,10)
        lab.tap(KEY_L)
        lab.tap(key)
        await lab.record(pose+"-release",10)
    lab.tap(KEY_T);lab.tap(KEY_T)
    for i in range(1,6):
        lab.tap(KEY_RIGHT)
        for key in [KEY_UP,KEY_DOWN]:
            lab.tap(key)
            await lab.record(("lift-" if key==KEY_UP else "curl-")+str(i),11)
            lab.tap(key)
            await lab.record("settle-"+str(i),8)
    lab.tap(KEY_RIGHT);lab.tap(KEY_T)
    for lod in ["near","far"]:
        for i in 2:
            var settings=MIX if i==0 else VARIANT
            for key in settings:lab.change(key,settings[key])
            lab.tap(KEY_TAB)
        await lab.record(lod+"-edit",6)
        lab.tap(KEY_DOWN)
        await lab.record(lod+"-curl",11)
        lab.tap(KEY_DOWN)
        await lab.record(lod+"-relax",9)
        for i in 3:lab.tap(KEY_L)
        await lab.record(lod+"-pads",6)
        lab.tap(KEY_L)
        lab.tap(KEY_W)
        await lab.record(lod+"-walk",59)
        lab.tap(KEY_W)
        await lab.record(lod+"-stop",35)
        lab.tap(KEY_N)
    lab.tap(KEY_6)
    lab.tap(KEY_W)
    await lab.record("slow-walk",61)
    lab.tap(KEY_6)
    for part in ["skin","bone","flexor","pad"]:
        await lab.record("frozen-"+part,12)
        lab.tap(KEY_L)
    lab.tap(KEY_6)
    await lab.record("resume-walk",21)
    lab.tap(KEY_W)
    await lab.record("resume-stop",35)
    lab.tap(KEY_5)
    lab.tap(KEY_F3)
    lab.tap(KEY_W)
    await lab.record("profile",59)
    lab.tap(KEY_W)
    await lab.record("profile-stop",35)
    lab.tap(KEY_5)
    lab.tap(KEY_DOWN)
    await lab.record("closing",10)
    lab.tap(KEY_F10)
    await lab.record("saved",5)
