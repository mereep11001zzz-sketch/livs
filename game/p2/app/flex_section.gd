extends Control
# A true slice, perpendicular to the posed humerus. Only collect the
# section while the comparison is visible. The standard skin view needs no section data.
var actor
var base
var domains={}
var fk
var org
var along
var side
var anterior
var layer_segments={}
var peak=0.
var depth=0.
var level=.53
var lod

func prepare(a):
    actor=a
    lod=int(a.far_view)
    a.ensure_tissues()
    if base==a.body.mesh:return
    base=a.body.mesh
    domains.clear()
    for i in [lod,2,3,4]:
        var ar=a.meshes[i].mesh.surface_get_arrays(0)
        var ids={}
        var allowed={}
        if i>=2:
            var name=["Structure","Muscle","Support"][i-2]
            for path in a.meta.arm_paths[name]:
                if path[1]=="L" and path[2]==0:
                    for j in range(int(path[3]),int(path[4])):allowed[j]=true
        else:
            var arm_id=a.rig.find_bone("ArmL")
            for j in a.orig[i].size():
                for k in range(4*j,4*j+4):
                    if a.idx[i][k]==arm_id and a.wts[i][k]>.24:allowed[j]=true
        var tris=PackedInt32Array()
        var src=ar[Mesh.ARRAY_INDEX]
        for j in range(0,src.size(),3):
            if allowed.has(src[j]) and allowed.has(src[j+1]) and allowed.has(src[j+2]):
                for t in 3:
                    ids[src[j+t]]=true
                    tris.append(src[j+t])
        domains[i]=[ids.keys(),tris,ar[0],src]

func local_point(i,j):
    var a=actor
    if i<2:return a.deform(j,fk)
    var v=domains[i][2][j]
    if i==3:v+=a.muscle_offset(j)
    if i==4:
        v+=a.belly.offset(i,j)
        v+=a.support_offsets[1][j]*a.elbow_amount.x+a.support_offsets[2][j]*a.elbow_amount.y+a.support_offsets[5][j]*a.advance
    var p=Vector3.ZERO
    for k in range(4*j,4*j+4):p+=(fk[a.idx[i][k]]*v)*a.wts[i][k]
    return p

func shift(i,j):
    var delta=actor.belly.offset(i,j)
    var result=Vector3.ZERO
    if delta!=Vector3.ZERO:
        for k in range(4*j,4*j+4):result+=(fk[actor.idx[i][k]].basis*delta)*actor.wts[i][k]
    return result

func plane_point(p):
    p=actor.to_global(p)-org
    return Vector3(side.dot(p),anterior.dot(p),along.dot(p))*1000.

func slice_triangles(verts,tri):
    var lines=PackedVector2Array()
    for j in range(0,tri.size(),3):
        var p=verts[tri[j]]
        var q=verts[tri[j+1]]
        var r=verts[tri[j+2]]
        if (p.z<0.)==(q.z<0.) and (p.z<0.)==(r.z<0.):continue
        for pair in [[p,q],[q,r],[r,p]]:
            var b=pair[0]
            var c=pair[1]
            if (b.z<0.)!=(c.z<0.):
                var t=b.lerp(c,b.z/(b.z-c.z))
                lines.append(Vector2(t.x,-t.y))
    return lines

func collect(a):
    prepare(a)
    fk=a.transforms()
    var shoulder=a.to_global(a.pivot("ArmL").origin)
    var elbow=a.to_global(a.pivot("ForeL").origin)
    org=shoulder.lerp(elbow,level)
    along=(elbow-shoulder).normalized()
    side=(a.global_transform.basis*a.pivot("ArmL").basis*(Vector3.BACK.cross(a.rest.ForeL-a.rest.ArmL))).normalized()
    anterior=along.cross(side).normalized()
    side=anterior.cross(along).normalized()
    layer_segments.clear()
    peak=0.
    for i in [lod,2,3,4]:
        var points={}
        var reference={}
        for j in domains[i][0]:
            var p=local_point(i,j)
            points[j]=plane_point(p)
            if i==lod:
                var delta=shift(i,j)
                reference[j]=plane_point(p-delta)
                peak=maxf(peak,(a.global_transform.basis*delta).length()*1000.)
        layer_segments[i]=slice_triangles(points,domains[i][1])
        if i==lod:layer_segments[-1]=slice_triangles(reference,domains[i][1])
    depth=0.
    if not layer_segments[lod].is_empty() and not layer_segments[-1].is_empty():
        var depths=[]
        for i in [lod,-1]:
            var top=INF
            for q in layer_segments[i]:top=minf(top,q.y)
            depths.append(top)
        depth=depths[1]-depths[0]
    sample_lengths()
    inspect_attachment()
    queue_redraw()

var rest_mm=[]
var posed_mm=[]
func sample_lengths():
    # Material ring centroids of this individual's left brachialis. The
    # reference is the current morph in bind space, independent of M.
    rest_mm.clear()
    posed_mm.clear()
    var start=-1
    for path in actor.meta.arm_paths.Muscle:
        if path[0]=="Brachialis" and path[1]=="L":start=int(path[3])
    assert(start>=0)
    var prior=Vector3.ZERO
    var former=Vector3.ZERO
    for ring in 15:
        var bind=Vector3.ZERO
        var current=Vector3.ZERO
        for j in range(start+16*ring,start+16*(ring+1)):
            bind+=domains[3][2][j]
            current+=local_point(3,j)
        bind/=16.
        current/=16.
        if ring>0:
            rest_mm.append((actor.global_basis*(bind-prior)).length()*1000.)
            posed_mm.append((actor.global_basis*(current-former)).length()*1000.)
        prior=bind
        former=current

# A local orthographic projection of the posed ulna and the last two
# sections of both heads. The view is not a hidden-surface test.
var proximal=true
var insertion_scale=0.
var footprints=[]
var overlay=[]
func inspect_attachment():
    footprints.clear()
    overlay.clear()
    var base_ring=int(actor.meta.arm_paths.Structure[0 if proximal else 1][3])+(96 if proximal else 32)
    var paths=actor.meta.arm_paths.Muscle
    var centers=[]
    var ends=[]
    for part in [paths[-1],paths[3]]:
        var tip=int(part[3])+16 if proximal else int(part[4])
        ends.append(tip)
        var center=Vector3.ZERO
        for j in range(tip-16,tip):center+=actor.to_global(local_point(3,j))
        centers.append(center/16.)
    var origin=centers[0].lerp(centers[1],.5)
    var right=(centers[1]-centers[0]).normalized()
    if proximal:right=-right
    var radial=origin
    var shaft=Vector3.ZERO
    var bone_sections=[]
    for k in 2:
        var center=Vector3.ZERO
        for j in range(base_ring+16*k,base_ring+16*(k+1)):center+=actor.to_global(local_point(2,j))
        bone_sections.append(center/16.)
    if proximal:
        right=(bone_sections[1]-bone_sections[0]).normalized()
        shaft=bone_sections[0].lerp(bone_sections[1],.28)
    else:shaft=bone_sections[0].lerp(bone_sections[1],.5)
    radial-=shaft
    var up=(radial-right*right.dot(radial)).normalized()
    if proximal:up=up.rotated(right,-.88)
    var eye=right.cross(up)
    var zoom=3.5 if proximal else 3.65
    for n in 3:
        var start=base_ring-16 if n==0 else ends[n-1]-48
        var count=48
        if proximal:
            start=base_ring if n==0 else ends[n-1]-16
            count=32 if n==0 else 64
        var finish=start+count
        var slot=2 if n==0 else 3
        var xyz=[]
        var local=[]
        for j in range(start,finish):
            var v=actor.to_global(local_point(slot,j))-origin
            xyz.append(v)
            var p=Vector2(v.dot(right),-v.dot(up))*1000.
            local.append(p)
            if proximal:
                if p.x<0.:zoom=minf(zoom,78./-p.x)
                if p.x>0.:zoom=minf(zoom,160./p.x)
                if absf(p.y)>.001:zoom=minf(zoom,82./absf(p.y))
                continue
            if p.x<0.:zoom=minf(zoom,188./-p.x)
            if p.x>0.:zoom=minf(zoom,52./p.x)
            if p.y<0.:zoom=minf(zoom,110./-p.y)
            if p.y>0.:zoom=minf(zoom,59./p.y)
        var indices=domains[slot][3]
        var mm2=0.
        for t in range(0,indices.size(),3):
            var i=indices[t]-start
            if i<0 or i>=count:continue
            var j=indices[t+1]-start
            var k=indices[t+2]-start
            if mini(j,k)<0 or maxi(j,k)>=count:continue
            var face=(xyz[j]-xyz[i]).cross(xyz[k]-xyz[i])
            var patch=n>0 and (maxi(i,maxi(j,k))<16 if proximal else mini(i,mini(j,k))>=32)
            if patch:mm2+=face.length()*500000.
            var shade=.53+.47*absf(face.normalized().dot(eye))
            var tint=[Color("d3c6a3"),Color("54b9eb"),Color("ff916e")][n]
            tint=Color(tint.r*shade,tint.g*shade,tint.b*shade)
            overlay.append([1. if patch else ((xyz[i]+xyz[j]+xyz[k])/3.).dot(eye),local[i],local[j],local[k],Color("ffde81") if patch else tint])
        if n>0:footprints.append(mm2)
    overlay.sort_custom(func(a,b):return a[0]<b[0])
    insertion_scale=zoom
    for tri in overlay:
        for j in range(1,4):tri[j]*=zoom

func draw_insertion():
    if footprints.size()!=2:return
    var anchor=Vector2(-875,-68)
    draw_rect(Rect2(anchor,Vector2(264,296)),Color("0a1a2af4"))
    draw_string(ThemeDB.fallback_font,anchor+Vector2(16,26),"HUMERUS     /     3  Switch" if proximal else "ULNA     /     3  Switch",HORIZONTAL_ALIGNMENT_LEFT,-1,16,Color("8de9d2"))
    for tri in overlay:
        var c=anchor+(Vector2(90,121) if proximal else Vector2(200,152))
        draw_primitive(PackedVector2Array([c+tri[1],c+tri[2],c+tri[3]]),PackedColorArray([tri[4],tri[4],tri[4]]),PackedVector2Array())
    draw_line(anchor+Vector2(16,203),anchor+Vector2(16+10.*insertion_scale,203),Color("adc4d7"),2.)
    draw_string(ThemeDB.fallback_font,anchor+Vector2(16,196),"10 mm",HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("adc4d7"))
    for i in 2:
        var p=anchor+Vector2(16,240+21*i)
        var tint=[Color("72cbf7"),Color("ff9b7a")][i]
        draw_string(ThemeDB.fallback_font,p,["Deep","Superficial"][i],HORIZONTAL_ALIGNMENT_LEFT,-1,15,tint)
        draw_string(ThemeDB.fallback_font,p+Vector2(134,0),"%.2f mm²"%footprints[i],HORIZONTAL_ALIGNMENT_LEFT,-1,15,tint)
    draw_string(ThemeDB.fallback_font,anchor+Vector2(16,282),"Gold    /    attachment surfaces",HORIZONTAL_ALIGNMENT_LEFT,-1,13,Color("ffde81"))

func label(y,text,color="bcd0df",font_size=15):
    draw_string(ThemeDB.fallback_font,Vector2(17,y),text,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,Color(color))

func _draw():
    if not actor or not layer_segments.has(lod):return
    draw_insertion()
    draw_rect(Rect2(0,0,250,410),Color("0a1a2af9"))
    label(27,"UPPER ARM    /    53%","8de9d2",16)
    label(49,"Anterior   ↑       Left arm","adc4d7",14)
    var pos=Vector2(126,174)
    for radius in [20,40,60]:
        draw_arc(pos,radius*1.63,0,TAU,80,Color("264059"),1.,true)
    draw_line(pos-Vector2(107,0),pos+Vector2(107,0),Color("37546b"))
    draw_line(pos-Vector2(0,105),pos+Vector2(0,105),Color("37546b"))
    for i in [2,3,4,-1,lod]:
        var tint={2:"fff5ce",3:"f47f6d",4:"ffc468",-1:"7896c8",lod:"84ffde"}[i]
        var points=layer_segments[i].duplicate()
        for j in points.size():points[j]=points[j]*1.63+pos
        if points.size()>0:draw_multiline(points,Color(tint),1.9 if i==lod else 1.35,true)
    draw_line(Vector2(19,273),Vector2(51.6,273),Color("adc4d7"),2.)
    draw_string(ThemeDB.fallback_font,Vector2(19,265),"20 mm",HORIZONTAL_ALIGNMENT_LEFT,-1,11,Color("adc4d7"))
    label(293,"Skin   %+.2f mm    /    Control"%depth,"84ffde",14)
    label(311,"Muscle     Support     Bone","ffc68f",14)
    draw_line(Vector2(17,319),Vector2(233,319),Color("345169"))
    label(338,"SUPERFICIAL   /   vs rest","e7f2fa",14)
    var ratios=[]
    for j in rest_mm.size():ratios.append(100.*(posed_mm[j]/rest_mm[j]-1.))
    var span=maxf(45.,maxf(absf(ratios.min()),absf(ratios.max())))
    for j in ratios.size():
        var h=ratios[j]*23./span
        draw_rect(Rect2(17+15.5*j,363-maxf(0.,h),12,maxf(.7,absf(h))),Color("7ddbc6" if h<=0. else "ffb470"))
    draw_line(Vector2(16,363),Vector2(232,363),Color("87a9c1"))
    label(403,"Min  %+.1f%%      Max  %+.1f%%"%[ratios.min(),ratios.max()],"c5dce7",14)
