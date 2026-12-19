extends SceneTree
func _initialize():call_deferred("go")
func buf(f,data):
    var bytes=data.to_byte_array()
    f.store_32(bytes.size())
    f.store_buffer(bytes)
func go():
    var root_path=OS.get_environment("LIVS_FACE_OUT")
    var log=FileAccess.open(root_path.path_join("measure.jsonl"),FileAccess.WRITE)
    for sex in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var raw=FileAccess.open(root_path.path_join(sex+str(lod)+".raw"),FileAccess.WRITE)
            var faces=a.library[sex][1+lod][0][Mesh.ARRAY_INDEX]
            var keep=PackedInt32Array()
            var lookup={}
            for j in a.orig[lod].size():
                if a.orig[lod][j].y>a.meta.eye[1]-.175:
                    lookup[j]=keep.size()
                    keep.append(j)
            var tri=PackedInt32Array()
            for j in range(0,faces.size(),3):
                if lookup.has(faces[j]) and lookup.has(faces[j+1]) and lookup.has(faces[j+2]):
                    for d in 3:tri.append(lookup[faces[j+d]])
            buf(raw,tri)
            buf(raw,keep)
            var pieces=[]
            for item in a.expression.parts:
                var ar=item[0].mesh.surface_get_arrays(0)
                buf(raw,ar[Mesh.ARRAY_INDEX])
                pieces.append(ar[0])
            for profile in [0,1,-1,2]:
                var shape={}
                for k in ["Skull","Lid","Brow","Cheek","Age","Nose","Lip","Ear","Jaw"]:
                    if profile:shape[k]=profile if profile!=2 else (.75 if k in ["Brow","Nose","Lip","Cheek"] else -.5)
                a.update_body(shape)
                for phase in 3:
                    for step in 11:
                        var u=float(step)/10.
                        var shut=u if phase!=1 else 0.
                        var gape=u if phase!=0 else 0.
                        var yaw=sin(2.*u*PI)*.63 if phase==2 else 0.
                        a.pose(0.,0.,0.,0.,0.,shut,gape,yaw)
                        var tr=a.transforms()
                        var row=a.expression.capture(a,tr)
                        row.merge({"sex":sex,"lod":lod,"profile":profile,"phase":phase,"step":step,"turn":yaw})
                        log.store_line(JSON.stringify(row,"",true,true))
                        var inv=a.pivot("Head").affine_inverse()
                        var vertices=PackedVector3Array()
                        for j in keep:vertices.append((inv*a.deform(j,tr))*1000.)
                        buf(raw,vertices)
                        for k in 3:buf(raw,a.expression.parts[k][0].transform*pieces[k])
            raw.close()
            print(sex,lod," captured")
        a.free()
    log.close()
    quit()
