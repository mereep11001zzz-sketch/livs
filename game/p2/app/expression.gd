extends RefCounted
# Surface animation weights. The iris is painted in globe space. It never scales with blink.
var deltas=[{},{}]
var amounts=[0.,0.]
var lid_value=0.
var probes=[[],[]]
static var iris
static func eye_material():
    if iris:return iris
    var shader=Shader.new()
    shader.code="""
shader_type spatial;
varying vec3 meridian;
void vertex(){meridian=normalize(VERTEX);}
void fragment(){
    vec2 q=meridian.xy-vec2(0.,.044);
    float radius=length(q);
    vec3 ivory=vec3(.90,.88,.80);
    float a=atan(q.y,q.x);
    float grain=.026*sin(a*52.+2.*sin(17.*a))+.014*cos(a*97.);
    vec3 jade=mix(vec3(.17,.38,.40),vec3(.10,.22,.25),smoothstep(-.2,.22,q.y))+grain;
    jade=mix(jade,vec3(.063,.116,.135),smoothstep(.306,.373,radius));
    vec3 shade=mix(jade,ivory,smoothstep(.39,.41,radius));
    shade=mix(vec3(.035,.056,.072),shade,smoothstep(.172,.194,radius));
    shade*=1.-.15*smoothstep(.04,.45,q.y);
    float shine=1.-smoothstep(.061,.084,length(q-vec2(-.13,.16)));
    shine+=.67*(1.-smoothstep(.017,.038,length(q-vec2(.18,-.11))));
    ALBEDO=mix(shade,vec3(.99),shine);
    ROUGHNESS=.38;
    SPECULAR=.17;
}
"""
    iris=ShaderMaterial.new()
    iris.shader=shader
    return iris

static func tint(ar,data):
    var colors=PackedColorArray()
    colors.resize(ar[0].size())
    colors.fill(Color.WHITE)
    for k in data[0].size():
        var v=data[1][k]
        colors[data[0][k]]=Color(v.x,v.y,v.z)
    ar[Mesh.ARRAY_COLOR]=colors
func fit(lod,data,lid):
    probes[lod]=data.Points[0]
    lid_value=lid
    var dest=deltas[lod]
    dest.clear()
    for index in 2:
        var name=["Blink","HalfBlink"][index]
        var d=data[name]
        for i in d[0].size():
            var k=d[0][i]
            if not dest.has(k):dest[k]=[Vector3.ZERO,Vector3.ZERO]
            dest[k][index]=d[1][i]
    if lid!=0:
        for i in data.Lid[0].size():
            var k=data.Lid[0][i]
            if not dest.has(k):dest[k]=[Vector3.ZERO,Vector3.ZERO]
            var v=data.Lid[1][i]*lid
            dest[k][0]-=v
            dest[k][1]-=v*.5
func adjust(name,data,target):
    if lid_value!=0 and name in ["Blink","HalfBlink"]:
        var w=lid_value*(.5 if name=="HalfBlink" else 1.)
        for i in data.Lid[0].size():target[data.Lid[0][i]]-=w*data.Lid[1][i]
    return target
func normals(original,normal_deltas):
    var n=original.duplicate()
    for i in normal_deltas[0].size():
        var k=normal_deltas[0][i]
        n[k]=(n[k]+normal_deltas[1][i]).normalized()
    return n
func express(body,blink):
    amounts[0]=maxf(0.,blink*2.-1.)
    amounts[1]=1.-absf(blink*2.-1.)
    for k in 2:body.set_blend_shape_value(k,amounts[k])
func at(lod,k):
    var a=deltas[lod][k]
    return a[0]*amounts[0]+a[1]*amounts[1]
func capture(a,tr=[]):
    if not tr:tr=a.transforms()
    var points=probes[int(a.far_view)]
    var head=a.pivot("Head")
    var inv=head.affine_inverse()
    var eyes=[]
    for i in 2:
        var rim=[]
        for j in 36:rim.append(inv*a.deform(points[i*36+j],tr))
        var x=a.eyes[1-i].position.x
        var section=[]
        for j in 36:
            var u=rim[j-1]
            var v=rim[j]
            if (u.x<x)!=(v.x<x):section.append(lerpf(u.y,v.y,(x-u.x)/(v.x-u.x))*1000.)
        section.sort()
        assert(section.size()==2)
        eyes.append([section[-1],section[0],section[-1]-section[0],a.eyes[1-i].scale.x*1000.,a.eyes[1-i].visible])
    var lips=[]
    for j in [72,86,100]:
        var point=inv*a.deform(points[j],tr)
        lips.append([point.x*1000.,point.y*1000.,point.z*1000.])
    var bone=inv*a.pivot("Mandible")
    return {"eyes":eyes,"lips":lips,"gape":lips[0][1]-lips[1][1],"weights":amounts.duplicate(),"pivot":[bone.origin.x,bone.origin.y,bone.origin.z],"angle":rad_to_deg(bone.basis.get_rotation_quaternion().get_angle())}
