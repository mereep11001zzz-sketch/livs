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
            if r.get("stage","").begins_with("swing-1-0-"):groups[int(r.config.models[0].get("Skull",0))].append(r)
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
            # The hair and lining transforms are shared by the three styles.
            for profile in [-1,0,1]:
                var reference=groups[profile]
                a.update_body({"Skull":float(profile),"Ear":float(profile)})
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
                        assert(absf(expected.head[0]-a.pivot("Head").basis.z.x)<.00001)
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
                    for k in ["Blink","Open"]:
                        var shape=a.library[sex][1+lod][1][k]
                        var amount=blink if k=="Blink" else jaw*(1.-blink)
                        if amount<=0:continue
                        for j in shape[0].size():
                            var idx=shape[0][j]
                            var delta=Vector3.ZERO
                            for r in range(idx*4,idx*4+4):
                                delta+=tr[a.idx[lod][r]].basis*shape[1][j]*a.wts[lod][r]
                            p[idx]+=a.global_basis*delta*amount
                    buf(f,p)
                f.close()
            print(sex,lod," captured")
        a.free()
    quit()
