extends SceneTree
# Export pre-upload morph target arrays and actual mesh indices at selected pose times.
var dest=OS.get_environment("LIVS_GROOM_OUT")
func _initialize():call_deferred("go")
func buf(f,data):
    var b=data.to_byte_array()
    f.store_32(b.size())
    f.store_buffer(b)
func write_shape(f,obj):
    var ar=obj.mesh.surface_get_arrays(0)
    buf(f,ar[Mesh.ARRAY_INDEX])
    buf(f,ar[0])
func go():
    var input=OS.get_environment("LIVS_REPLAY")
    var groups={-1:[],0:[],1:[]}
    if input!="":
        var stream=FileAccess.open(input,FileAccess.READ)
        while not stream.eof_reached():
            var row=stream.get_line()
            if row.is_empty():continue
            var r=JSON.parse_string(row)
            if OS.get_environment("LIVS_CHEST_TRACE")=="1":
                if r.get("stage","").begins_with("long0-"):groups[-1].append(r)
            elif r.get("stage","").begins_with("swing-1-0-"):groups[int(r.config.models[0].get("Skull",0))].append(r)
        if OS.get_environment("LIVS_CHEST_TRACE")=="1":
            for p in [0,1]:groups[p]=groups[-1]
        for block in groups.values():assert(block.size()==72)
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            for style in [1,2,3]:
                a.dress(style,0)
                var prefix=sex+str(lod)+str(style)
                var f=FileAccess.open(dest.path_join(prefix+".hair"),FileAccess.WRITE)
                write_shape(f,a.hair)
                var targets=a.groom_probe
                assert(targets.size()==a.hair.mesh.get_blend_shape_count())
                f.store_32(targets.size())
                for morph in targets:buf(f,morph[0])
                write_shape(f,a.lining)
                f.close()
            # Shared head transform and five common weights. Long hair adds
            # tilt and clearance. Capture its superset for all three strips.
            a.dress(2,0)
            for profile in [-1,0,1]:
                var reference=groups[profile]
                var config={"Skull":float(profile),"SkullDepth":float(profile),"Ear":float(profile)}
                if OS.get_environment("LIVS_CHEST_STRESS")=="1":
                    for field in ["RibDepth","RibWidth","Chest","ChestSet","ChestWidth","ChestHeight","Pectoral","ChestProfile"]:config[field]=1.
                a.update_body(config)
                a.speed=1./30.
                a.previous=0.
                a.angular=0.
                a.swing=0.
                var f=FileAccess.open(dest.path_join(sex+str(lod)+"_"+str(profile)+".skin"),FileAccess.WRITE)
                buf(f,a.body.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX])
                for frame in 72:
                    var turn=.63*sin(frame/6.) if frame<=37 else 0.
                    var blink=maxf(0.,1.-absf(frame-19.)/5.)
                    var jaw=clampf(1.-absf(frame-28.)/9.,0.,1.)
                    if reference:
                        turn=reference[frame].turn
                        blink=reference[frame].blink
                        jaw=reference[frame].pose["74"]
                    a.pose(0,0,0,0,0,blink,jaw,turn)
                    if reference:
                        var expected=reference[frame].models[0]
                        assert(absf(expected.swing-a.swing)<.00001)
                        if OS.get_environment("LIVS_CHEST_TRACE")!="1" or profile==-1:
                            assert(absf(expected.head[0]-a.pivot("Head").basis.z.x)<.00001)
                        if OS.get_environment("LIVS_CHEST_TRACE")=="1":
                            assert(absf(reference[frame].clearance[0 if sex=="M" else 1]-a.curtain_fit)<.00001)
                    if not reference and not frame in [0,5,9,15,19,24,28,34,38,41,52,71]:continue
                    var tm=a.hair.global_transform
                    assert(tm.is_equal_approx(a.lining.global_transform))
                    var data=PackedFloat32Array([frame,turn,blink,jaw,a.swing])
                    for v in [tm.basis.x,tm.basis.y,tm.basis.z,tm.origin]:data.append_array([v.x,v.y,v.z])
                    for j in a.hair.mesh.get_blend_shape_count():data.append(a.hair.get_blend_shape_value(j))
                    buf(f,data)
                    var p=PackedVector3Array()
                    var tr=a.transforms()
                    for j in a.orig[lod].size():p.append(a.to_global(a.deform(j,tr)))
                    buf(f,p)
                f.close()
            print(sex,lod," captured")
        a.free()
    quit()
