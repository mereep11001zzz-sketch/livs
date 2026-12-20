extends RefCounted
# Diagnostic overlay on a fixed patch of each actor's real triangle mesh.
# Model coordinates, no screen-space area approximation. Render only in 9 / L.
var previous=null
var indices=PackedInt32Array()
var vertices=PackedInt32Array()
var rest_area=PackedFloat32Array()
var neighbors=[]
var mesh_node
const COOL=Color("59dfd6")
const MID=Color("f3dfc3")
const WARM=Color("fda44d")
const HOT=Color("d9574a")

func hide():
    if is_instance_valid(mesh_node):mesh_node.hide()

func prepare(a,lod):
    previous=a.body.mesh
    indices.clear()
    rest_area.clear()
    neighbors.clear()
    var points=a.orig[lod]
    var tris=a.library[a.sex][lod+1][0][Mesh.ARRAY_INDEX]
    var used={}
    var edges={}
    for j in range(0,tris.size(),3):
        var i=tris[j]
        var k=tris[j+1]
        var m=tris[j+2]
        var center=(points[i]+points[k]+points[m])/3.
        if absf(center.y-a.rest.ThighL.y)>.24:continue
        var inside=false
        for side in ["L","R"]:
            var head=a.rest["Thigh"+side]
            var axis=a.rest["Shin"+side]-head
            var t=(center-head).dot(axis)/axis.length_squared()
            if t>=-.12 and t<=.32 and (center-head-axis*t).length()<.142:
                inside=true
                break
        if not inside:continue
        var face=rest_area.size()
        rest_area.append((points[k]-points[i]).cross(points[m]-points[i]).length())
        for u in 3:
            var first=tris[j+u]
            var other=tris[j+(u+1)%3]
            var key=(mini(first,other)<<32)+maxi(first,other)
            if edges.has(key):neighbors.append(Vector2i(edges[key],face))
            else:edges[key]=face
            indices.append(first)
            used[first]=true
    vertices=PackedInt32Array(used.keys())

func ramp(t):
    if t<.72:return HOT.lerp(WARM,inverse_lerp(.42,.72,maxf(.42,t)))
    if t<1.:return WARM.lerp(MID,inverse_lerp(.72,1.,t))
    return MID.lerp(COOL,clampf((t-1.)/.36,0.,1.))

func sample(a,show_map):
    var lod=int(a.far_view)
    if previous!=a.body.mesh:prepare(a,lod)
    var posed=PackedVector3Array()
    posed.resize(a.orig[lod].size())
    var tr=a.transforms()
    for j in vertices:posed[j]=a.deform(j,tr)
    var colors=PackedColorArray()
    var dots=PackedVector3Array()
    var normals=PackedVector3Array()
    var peak=0.
    var low=INF
    var index=0
    for i in rest_area.size():
        var p=posed[indices[3*i]]
        var q=posed[indices[3*i+1]]
        var r=posed[indices[3*i+2]]
        var cross=(r-p).cross(q-p)
        var scale=cross.length()/rest_area[i]
        var n=cross.normalized()
        normals.append(n)
        if scale<low:
            low=scale
            index=i
        peak=maxf(peak,scale)
        if show_map:
            var center=(p+q+r)/3.
            var col=ramp(scale)
            for v in [p,q,r]:
                dots.append(v.lerp(center,.064)+n*.00075)
                colors.append(col)
    var max_fold=0.
    var count=0
    for pair in neighbors:
        var angle=rad_to_deg(normals[pair.x].angle_to(normals[pair.y]))
        if angle>90.:count+=1
        max_fold=maxf(angle,max_fold)
    if show_map:
        if not is_instance_valid(mesh_node):
            mesh_node=MeshInstance3D.new()
            mesh_node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            var mat=StandardMaterial3D.new()
            mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
            mat.vertex_color_use_as_albedo=true
            mesh_node.material_override=mat
            a.add_child(mesh_node)
        var ar=[]
        ar.resize(Mesh.ARRAY_MAX)
        ar[Mesh.ARRAY_VERTEX]=dots
        ar[Mesh.ARRAY_COLOR]=colors
        var surface=ArrayMesh.new()
        surface.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,ar)
        mesh_node.mesh=surface
        mesh_node.show()
    else:hide()
    return {"min_area":low,"max_area":peak,"max_angle":max_fold,"over90":count,"faces":rest_area.size(),"lod":lod,"minimum_face":[indices[index*3],indices[index*3+1],indices[index*3+2]]}
