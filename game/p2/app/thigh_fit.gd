extends RefCounted
# Diagnostic surfaces only. Use the current hip and knee, in bind coordinates.
# Blend back to the uncompressed volume at rest. Never adjust skin or pivots.
var fields={}
var first={}
var weights=[0.,0.,0.,0.,0.]

func ramp(x,a,b):
    var f=clampf((x-a)/(b-a),0.,1.)
    return f*f*(3.-2.*f)

func prepare(a,k,verts,ar,mesh,shapes):
    if not a.meta.has("thigh"):return
    var female=a.sex=="F"
    first[k]=shapes.size()
    fields[k]=[PackedVector3Array(),PackedVector3Array(),PackedVector3Array(),PackedVector3Array(),PackedVector3Array()]
    for field in fields[k]:field.resize(verts.size())
    for path in a.meta.thigh["Muscle" if k==3 else "Support"]:
        var side=path[1]
        var h=a.rest["Thigh"+side]
        var v=a.rest["Shin"+side]-h
        var w=Vector3.BACK.slide(v.normalized()).normalized()
        var start_index=int(path[2])
        if k==3 and path[0] in ["RF","Add"]:
            # Two tendon rings move with the pelvis. Only the belly follows the femur.
            start_index+=(20 if path[0]=="RF" else 32)
        for j in range(start_index,int(path[3])):
            var p=verts[j]-h
            var t=p.dot(v)/v.length_squared()
            var local=p-v*t
            var r=local.length()
            if r<.013:continue
            var normal=local/r
            var front=normal.dot(w)
            var rear=ramp(front,.12,-.66)
            var start=ramp(t,.28,.14)*ramp(front,.35,.78)
            var pinch=(.12 if female else .4)*start
            var end=ramp(t,.51,.81) if female else ramp(t,.55,.83)
            var depth=((.56 if female else .30)*end+ramp(t,.775,.852)*(.32 if female else .18))*rear
            var delta=(pinch+depth)*maxf(r-(.013 if female else .015),0.)
            var groin=ramp(t,.388,.26)*ramp(front,-.30,.53)*maxf(r-.019,0.)
            delta+=.101*groin
            if not female:
                # Accommodate the medial crease in the fuller anterior thigh.
                # Compress the cover and belly together, fading at the shaft.
                var inward=normal.dot(w.cross(v.normalized()))*(-1. if side=="L" else 1.)
                delta+=.084*groin*ramp(inward,.02,.33)*ramp(front,.28,.70)*ramp(t,.16,.25)
            delta+=(.142*ramp(t,.42,.28)*rear+.049*ramp(t,.635,.33)*ramp(front,.57,.91))*maxf(r-.018,0.)
            fields[k][0][j]=-normal*delta
            var lead=1 if side=="L" else 2
            # KneeTrack provides independent flexion after the planted-foot solve.
            var fold=ramp(t,.50,.775)*ramp(front,.30,-.57)
            fields[k][2+lead][j]=-normal*(fold*.66*maxf(r-.014,0.))
            fields[k][lead][j]=-normal*(.135*groin)
            fields[k][3-lead][j]=-normal*(.115*ramp(t,.398,.28)*maxf(r-.019,0.))
    for i in fields[k].size():
        var data=[]
        data.resize(Mesh.ARRAY_MAX)
        var bent=verts.duplicate()
        for j in range(int(a.meta.thigh["Muscle" if k==3 else "Support"][0][2]),verts.size()):
            bent[j]+=fields[k][i][j]
        data[0]=bent
        data[1]=ar[1]
        mesh.add_blend_shape(["Squat","SwingL","SwingR","FlexL","FlexR"][i])
        shapes.append(data)

func apply(a,bend,gait):
    weights=[bend,maxf(0.,gait),maxf(0.,-gait),maxf(0.,a.flex_weights[0]-bend),maxf(0.,a.flex_weights[2]-bend)]
    if a.layer<2:return
    for k in first:
        for j in weights.size():a.meshes[k].set_blend_shape_value(first[k]+j,weights[j])

func offset(k,j):
    if not fields.has(k):return Vector3.ZERO
    var delta=Vector3.ZERO
    for i in weights.size():delta+=fields[k][i][j]*weights[i]
    return delta
