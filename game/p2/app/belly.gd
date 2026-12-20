extends RefCounted
# The armature drives a single normalized correction per layer and LOD.
# Its control suppresses this correction alone, including on CPU probes.
var enabled=true
var angle=0.
var factor=0.
var weights=[0.,0.,0.,0.,0.]
var keys=[{},{},{},{},{}]
var slots=[-1,-1,-1,-1,-1]

func attach(a,i,ar,m,shapes):
    var src=a.library[a.sex][i+1][1]
    if not src.has("BellyGrip"):return
    var field=src.BellyGrip
    var bent=ar[0].duplicate()
    var cache=keys[i]
    for k in field[0].size():
        var j=field[0][k]
        bent[j]+=field[1][k]
        cache[j]=field[1][k]
    var shape=[]
    shape.resize(Mesh.ARRAY_MAX)
    shape[0]=bent
    shape[1]=a.expression.normals(ar[1],src.BellyGripNormal) if src.has("BellyGripNormal") else ar[1]
    slots[i]=shapes.size()
    m.add_blend_shape("BellyGrip")
    shapes.append(shape)

func apply(a):
    if a.special:return
    var fore=a.rest.HandL-a.rest.ForeL
    var rotation=a.rig.get_bone_pose_rotation(a.rig.find_bone("ForeL"))
    angle=fore.angle_to(rotation*fore)
    factor=smoothstep(.04,1.36,angle) if enabled else 0.
    var gain=factor*(1.+.19*(a.val("Biceps")*.45 if a.val("Biceps")<0. else a.val("Biceps")))
    var fat=clampf(a.allocation[0].get("DepotArm",0.),0.,1.)
    weights[3]=factor*(1.+.13*minf(0.,a.val("Biceps")))
    weights[4]=gain*(1.-.04*fat)
    weights[0]=gain*(1.-.14*fat)
    weights[1]=weights[0]
    var lod=int(a.far_view)
    if slots[lod]>=0:a.body.set_blend_shape_value(slots[lod],weights[lod])
    if a.layer>=2:
        for i in range(3,a.layer+2):
            if slots[i]>=0:a.meshes[i].set_blend_shape_value(slots[i],weights[i])

func offset(i,j):
    if weights[i]==0.:return Vector3.ZERO
    return keys[i].get(j,Vector3.ZERO)*weights[i]
