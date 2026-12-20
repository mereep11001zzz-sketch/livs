extends RefCounted
# Bind the saved triangles to the exact Win64 frame and camera. All world
# positions include the same skeleton and grips as the rendered instance.
const PROFILES=[{},{"Biceps":-1.},{"Biceps":.5},{"Biceps":1.},{"Fat":1.,"ArmShare":1.},{"Biceps":1.,"Triceps":.75,"Fat":1.,"ArmShare":1.},{"Biceps":.75,"Triceps":-.25,"Fat":.25,"ArmShare":-.5,"UpperArm":.25,"Forearm":-.25}]

static func data(f,b):
    var bytes=b.to_byte_array()
    f.store_32(bytes.size())
    f.store_buffer(bytes)

static func write_pose(view,path):
    var a=view.actor
    var stream=FileAccess.open(path,FileAccess.WRITE)
    var sha=HashingContext.new()
    sha.start(HashingContext.HASH_SHA256)
    for i in [view.lod,2,3,4]:
        var v=PackedVector3Array()
        var d=PackedVector3Array()
        var ids=PackedInt32Array(view.domains[i][0])
        var ar=a.meshes[i].mesh.surface_get_arrays(0)
        var tri=view.domains[i][1]
        if i==2:
            # Include both forearm bones for the insertion test. Keep the
            # upper-arm section displayed by the inspector unchanged.
            var start=int(a.meta.arm_paths.Structure[0][3])
            var stop=int(a.meta.arm_paths.Structure[2][4])
            ids=PackedInt32Array(range(start,stop))
            tri=PackedInt32Array()
            var indices=ar[Mesh.ARRAY_INDEX]
            for j in range(0,indices.size(),3):
                if indices[j]>=start and indices[j]<stop:
                    for k in 3:tri.append(indices[j+k])
        if i<2:
            # Keep the full surrounding skin for collisions with torso or forearm.
            ids.resize(a.orig[i].size())
            for j in ids.size():ids[j]=j
            tri=ar[Mesh.ARRAY_INDEX]
        for j in ids:
            v.append(a.to_global(view.local_point(i,j)))
            d.append(a.global_transform.basis*view.shift(i,j))
        for arr in [ids,tri,v,d]:
            data(stream,arr)
            sha.update(arr.to_byte_array())
    stream.close()
    return sha.finish().hex_encode()

static func snapshot(lab,event,j,n):
    var a=lab.people[lab.who]
    var v=lab.flex_panel
    event.flexor={"angle":a.belly.angle,"factor":a.belly.factor,"weights":a.belly.weights.duplicate(),"enabled":a.belly.enabled,"peak":v.peak,"depth":v.depth,"axis":[lab.triple(v.org),lab.triple(v.side),lab.triple(v.anterior),lab.triple(v.along)],"visible":v.visible,"local":j}
    event.flexor.rest_mm=v.rest_mm.duplicate()
    event.flexor.posed_mm=v.posed_mm.duplicate()
    event.flexor.proximal=v.proximal
    event.flexor.inset_scale=v.insertion_scale
    event.flexor.areas=v.footprints.duplicate()
    var actual=[]
    for i in [int(a.far_view),3,4]:
        var mesh=a.meshes[i]
        if mesh.visible:
            actual.append([i,mesh.get_blend_shape_value(a.belly.slots[i])])
    event.flexor.rendered=actual
    var peer=lab.people[1-lab.who]
    if j==n-1:
        var hasher=HashingContext.new()
        hasher.start(HashingContext.HASH_SHA256)
        hasher.update(peer.orig[int(peer.far_view)].to_byte_array())
        event.flexor.peer=hasher.finish().hex_encode()
        event.flexor.peer_drive=peer.belly.factor
        event.flexor.rest=[lab.triple(a.rest.ArmL),lab.triple(a.rest.ForeL),lab.triple(a.rest.HandL)]
        event.flexor.held=lab.triple(a.to_global(a.pivot("HandL").origin))
    var sampled=event.stage.ends_with("approach") or event.stage.ends_with("move") or event.stage.ends_with("release")
    var reference=event.stage.contains("-0-")
    if (sampled and (reference or j in [5,10,17])) or j==n-1:
        event.flexor.hash=write_pose(v,lab.folder.path_join("%04d.flex"%event.n))

static func sample(lab):
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.both(KEY_0)
    for i in 2:
        for lod in 2:
            for variant in PROFILES.size():
                lab.tap(KEY_0)
                for k in PROFILES[variant]:lab.change(k,PROFILES[variant][k])
                var id=["M","F"][i]+str(lod)+"-"+str(variant)+"-"
                lab.tap(KEY_G)
                lab.tap(KEY_4)
                await lab.record(id+"approach",26)
                await lab.record(id+"hold",8 if not variant else 2)
                lab.tap(KEY_M)
                await lab.record(id+"control",9 if not variant else 2)
                lab.tap(KEY_M)
                if variant in [0,5]:
                    for name in ["bone","muscle","support","skin"]:
                        lab.tap(KEY_L)
                        await lab.record(id+name,9)
                lab.tap(KEY_3)
                lab.tap(KEY_K)
                await lab.record(id+"move",24)
                await lab.record(id+"carry",8 if not variant else 2)
                lab.tap(KEY_M)
                await lab.record(id+"carrybase",8 if not variant else 2)
                lab.tap(KEY_M)
                lab.tap(KEY_G)
                await lab.record(id+"release",26)
                lab.tap(KEY_G)
            lab.tap(KEY_0)
            lab.tap(KEY_N)
        lab.tap(KEY_TAB)
