extends RefCounted
# A test-only snapshot of the final pose. No measurements run in normal play.
const PROFILES=[
    {},
    {"NeckLength":-1,"HeadHeight":-1,"Skull":-1,"SkullDepth":-1},
    {"NeckLength":1,"HeadHeight":1,"Skull":1,"SkullDepth":1},
    {"Fat":1,"RibDepth":1,"RibWidth":1,"Chest":1,"Pectoral":1,"Lat":1},
    {"Fat":-0.75,"RibDepth":-0.75,"RibWidth":-0.5,"Chest":-1,"Shoulders":-0.75},
    {"Posture":1,"Age":1,"Asymmetry":1,"Shoulders":1,"Deltoid":1},
    {"Posture":-0.5,"Age":-1,"Asymmetry":-1,"Fat":0.5,"Chest":0.5},
    {"NeckLength":-0.75,"Lat":0.75,"ChestSet":0.5,"Chest":0.5,"Pectoral":1,"RibWidth":0.5,"Age":0.5,"SkullDepth":-0.75}
]
var outputs=[]
var index=0
func sample(lab):
    lab.neutral()
    lab.pair=true
    lab.who=0
    lab.hair_id=[0,0]
    lab.alpha=3
    lab.wardrobe()
    lab.both(KEY_Y)
    lab.both(KEY_Y)
    for lod in 2:
        for k in PROFILES.size():
            var config=PROFILES[k]
            for i in 2:
                lab.tap(KEY_0)
                for field in config:lab.change(field,config[field])
                lab.tap(KEY_TAB)
            lab.tap(KEY_F6)
            lab.zoom=1.56
            lab.orbit=1.48
            begin_block(lab,k)
            lab.head_clock=lab.rig_frame
            lab.tap(KEY_Q)
            var label="fall-%d-%d"%[lod,k]
            await lab.record(label,9)
            lab.tap(KEY_R)
            await lab.record(label,3)
            lab.tap(KEY_B)
            lab.tap(KEY_J)
            await lab.record(label,26)
            lab.tap(KEY_R)
            lab.tap(KEY_Q)
            lab.tap(KEY_J)
            await lab.record(label,34)
            for output in outputs:output.close()
            outputs.clear()
        lab.tap(KEY_N)

func buffer(f,data):
    var bytes=data.to_byte_array()
    f.store_32(bytes.size())
    f.store_buffer(bytes)

func begin_block(lab,k):
    index=0
    for a in lab.people:
        a.previous=0.
        a.angular=0.
        a.swing=0.
        var tag=a.sex+str(int(a.far_view))
        if k==0:
            var h=FileAccess.open(lab.folder.path_join(tag+"2.hair"),FileAccess.WRITE)
            var ribbon=a.hair.mesh.get_meta("drape")
            buffer(h,ribbon[0])
            buffer(h,ribbon[1])
            h.store_32(ribbon[2].size())
            for delta in ribbon[2]:buffer(h,delta)
            var cap=a.lining.mesh.surface_get_arrays(0)
            buffer(h,cap[Mesh.ARRAY_INDEX])
            buffer(h,cap[0])
            h.close()
        var f=FileAccess.open(lab.folder.path_join(tag+"_"+str(k)+".skin"),FileAccess.WRITE)
        buffer(f,a.body.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX])
        outputs.append(f)

func snapshot(lab,event):
    event.turn=lab.blend[KEY_Q]*sin(lab.t*5)*.63
    event.local_frame=index
    for i in 2:
        var a=lab.people[i]
        var tm=a.hair.global_transform
        var meta=PackedFloat32Array([index,event.turn,event.blink,event.pose[KEY_J],a.swing])
        for v in [tm.basis.x,tm.basis.y,tm.basis.z,tm.origin]:
            meta.append_array([v.x,v.y,v.z])
        for j in a.hair.mesh.get_blend_shape_count():meta.append(a.hair.get_blend_shape_value(j))
        event.models[i].ribbon=Array(meta)
        var tr=a.transforms()
        var vertices=PackedVector3Array()
        vertices.resize(a.orig[int(a.far_view)].size())
        for j in vertices.size():vertices[j]=a.to_global(a.deform(j,tr))
        var hash_ctx=HashingContext.new()
        hash_ctx.start(HashingContext.HASH_SHA256)
        hash_ctx.update(vertices.to_byte_array())
        event.models[i].skin_sha256=hash_ctx.finish().hex_encode()
        buffer(outputs[i],meta)
        buffer(outputs[i],vertices)
    index+=1
