extends RefCounted
# Rotation about each ray's own MTP, after bending the foot towards
# the floor. Solve translation from the lowest posed forefoot vertex.
const MAX_ANGLE=30.
const COUNT=30
var tables={}
var pads=[[{},{}],[{},{}]]
var amount=[0.,0.]
var active=0
var lift=0.
var curl=0.
var peak=[0.,0.]

static func axis(a,d):
    var yaw=.30 if a.sex.begins_with("M") else .275
    return Vector3(cos(yaw),0,-d*sin(yaw))

func joints(a,side,d,amount):
    var normal=axis(a,d)
    for j in range(1,6):
        var tag=str(j)+side
        var selected=(active==0 or j==active) and amount==0.
        var ext=amount
        var ip=0.
        if selected:
            ext=deg_to_rad(17.*lift+13.*curl)
            ip=deg_to_rad(23.*curl)
        a.rotate_joint("Toe"+tag,normal,-ext)
        if j!=1:a.rotate_joint("ToeMid"+tag,normal,ip)
        a.rotate_joint("ToeEnd"+tag,normal,ip if j==1 else ip*.61)

func build(a,lod,d,side):
    var base=a.rest["Foot"+side]
    var forward=axis(a,d).cross(Vector3.UP)
    var sites=PackedVector3Array()
    var rows=PackedInt32Array()
    var factors=PackedFloat32Array()
    for j in a.soles[lod]:
        var p=a.orig[lod][j]
        if p.x*d<=0 or p.z<.04 or p.y>.021:continue
        # The opposite rotations cancel for every phalanx. Its effective
        # lever ends at the MTP, and for a foot-weighted point at the point.
        var lever=p-base
        var toe_mass=0.
        for k in range(4*j,4*j+4):
            var w=a.wts[lod][k]
            if w==0.:continue
            var name=String(a.rig.get_bone_name(a.idx[lod][k]))
            if name.begins_with("Toe"):
                toe_mass+=w
                lever+=w*(a.rest["Toe"+name.right(2)]-p)
        rows.append(j);factors.append(toe_mass)
        sites.append(Vector3(p.y,lever.y,lever.dot(forward)))
    var table=PackedVector3Array()
    var height=0.
    var advance=0.
    var old_s=0.
    var old_c=1.
    for i in COUNT+1:
        var angle=deg_to_rad(i*MAX_ANGLE/COUNT)
        var c=cos(angle)
        var s=sin(angle)
        var min_y=INF
        var nearest=Vector3.ZERO
        for p in sites:
            var y=p.x+p.y*(c-1.)-p.z*s
            if y<min_y:
                min_y=y
                nearest=p
        if i==0:height=min_y
        advance-=nearest.y*(s-old_s)+nearest.z*(c-old_c)
        table.append(Vector3.UP*(height-min_y)+forward*advance)
        old_s=s;old_c=c
    # Cancel shear in the contact patch. Compute one rest-space offset
    # per material point, using its own skin weights, on each body edit.
    var offsets=pads[lod][int(d<0)]
    offsets.clear()
    var c0=cos(deg_to_rad(MAX_ANGLE))
    var s0=sin(deg_to_rad(MAX_ANGLE))
    for k in sites.size():
        var p=sites[k]
        var clearance=p.x+p.y*(c0-1.)-p.z*s0+table[-1].y
        var gain=(1.-smoothstep(.0035,.012,p.x))*(1.-smoothstep(.005,.022,clearance))
        if gain==0.:continue
        var slip=p.y*s0+p.z*(c0-1.)+advance
        var c=factors[k]+(1.-factors[k])*c0
        var s=(1.-factors[k])*s0
        offsets[rows[k]]=-(forward*c+Vector3.UP*s)*(gain*slip/(c*c+s*s))
    return table

func attach(a,lod,am,bs,verts,normal):
    for j in 2:
        var side="L" if j==0 else "R"
        tables[side+str(lod)]=build(a,lod,1 if j==0 else -1,side)
        var skin=verts.duplicate()
        for k in pads[lod][j]:skin[k]+=pads[lod][j][k]
        var morph=[]
        morph.resize(Mesh.ARRAY_MAX)
        morph[0]=skin
        morph[1]=normal
        am.add_blend_shape("Plantar"+side)
        bs.append(morph)

func offset(a,d,side,angle):
    if angle<=0:return Vector3.ZERO
    var lod=int(a.far_view)
    var tag=side+str(lod)
    if not tables.has(tag):tables[tag]=build(a,lod,d,side)
    var value=clampf(rad_to_deg(angle)*COUNT/MAX_ANGLE,0.,COUNT)
    var lo=mini(COUNT-1,int(value))
    return tables[tag][lo].lerp(tables[tag][lo+1],value-lo)

# Compress plantar pads from below at heel rise, leaving the dorsal
# surface in place. This visual corrective does not estimate pressure.
func compress(a,mesh,shapes,verts,normals):
    for j in 2:
        var side="L" if j==0 else "R"
        var bent=verts.duplicate()
        for part in a.meta.foot_paths.Support:
            if part[1]!=side or not part[0].begins_with("Ball"):continue
            var top=-INF
            for k in range(int(part[2]),int(part[3])):top=maxf(top,verts[k].y)
            for k in range(int(part[2]),int(part[3])):bent[k].y+=.20*(top-verts[k].y)
        var morph=[]
        morph.resize(Mesh.ARRAY_MAX)
        morph[0]=bent
        morph[1]=normals
        mesh.add_blend_shape("Compress"+side)
        shapes.append(morph)
