extends Control
# Intersect the actual rest meshes in one orthonormal femur frame. Dimensions
# below are millimetres. Only the interface converts them to display pixels.
const LEVELS=[.32,.40,.50,.60,.70]
const NAMES=["RF","VI","VL","VM","Add","MedHam","LatHam"]
const INK=["ffb08a","ea776f","dc695c","f78d70","a58aca","738fd4","5499bd"]
const TEXT=Color("edf3f7")
const MUTED=Color("95acc3")
const MINT=Color("83e1c3")
var side="L"
var level=2
var lab
var metrics=[]
var axis
var origin
var lateral
var forward

func cut(verts,tri,lo,hi):
    var links={}
    var dots={}
    for i in range(0,tri.size(),3):
        if tri[i]<lo or tri[i]>=hi:continue
        var a=tri[i]
        var b=tri[i+1]
        var c=tri[i+2]
        var sa=axis.dot(verts[a]-origin)
        var sb=axis.dot(verts[b]-origin)
        var sc=axis.dot(verts[c]-origin)
        if (sa<0)==(sb<0) and (sb<0)==(sc<0):continue
        var ids=[a,b,c]
        var ds=[sa,sb,sc]
        var ends=[]
        for k in 3:
            var j=(k+1)%3
            if (ds[j]<0)==(ds[k]<0):continue
            var u=ids[k]
            var v=ids[j]
            var key=(mini(u,v)<<32)+maxi(u,v)
            if not dots.has(key):
                var q=verts[u].lerp(verts[v],ds[k]/(ds[k]-ds[j]))-origin
                dots[key]=Vector2(q.dot(lateral),-q.dot(forward))*1000.
                links[key]=[]
            ends.append(key)
        links[ends[0]].append(ends[1])
        links[ends[1]].append(ends[0])
    var loops=[]
    while not links.is_empty():
        var start=links.keys()[0]
        var id=start
        var loop=PackedVector2Array()
        while links.has(id):
            var next=links[id]
            if loop.is_empty() or loop[-1].distance_to(dots[id])>.001:loop.append(dots[id])
            links.erase(id)
            id=next[0] if links.has(next[0]) else next[1]
        if loop.size()<3:continue
        if loop[0].distance_to(loop[-1])<.001:loop.resize(loop.size()-1)
        var area=0.
        for j in loop.size():area+=loop[j-1].cross(loop[j])
        loops.append({"ring":loop,"area":absf(area)*.5})
    loops.sort_custom(func(a,b):return a.area>b.area)
    return loops

func section(a):
    a.ensure_tissues()
    var hip=a.rest["Thigh"+side]
    var knee=a.rest["Shin"+side]
    origin=hip.lerp(knee,LEVELS[level])
    axis=(knee-hip).normalized()
    forward=Vector3.BACK.slide(axis).normalized()
    lateral=forward.cross(axis)*(1 if side=="L" else -1)
    var result={}
    for k in [int(a.far_view),2,3,4]:
        var verts=a.orig[k] if k<2 else a.section_vertices[k]
        var tri=a.library[a.sex][k+1][0][Mesh.ARRAY_INDEX]
        if k<2:
            for loop in cut(verts,tri,0,verts.size()):
                if Geometry2D.is_point_in_polygon(Vector2.ZERO,loop.ring):
                    result.Skin=loop
                    break
        else:
            var paths=a.meta.knee.Structure if k==2 else a.meta.thigh["Muscle" if k==3 else "Support"]
            for path in paths:
                if path[1]!=side or (k==2 and path[0]!="Femur"):continue
                var rows=cut(verts,tri,int(path[2]),int(path[3]))
                if rows.size()!= (2 if k==4 else 1):continue
                result[path[0]]=rows[0]
                if k==4:result.Deep=rows[1]
    return result

func label(x,y,msg,px=15,c=TEXT):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),msg,HORIZONTAL_ALIGNMENT_LEFT,-1,px,c)

func paint(item,center,color):
    var line=PackedVector2Array()
    for point in item.ring:line.append(center+point*1.48)
    draw_colored_polygon(line,color)
    line.append(line[0])
    draw_polyline(line,Color("122034"),1.35,true)

func _draw():
    metrics.clear()
    draw_rect(Rect2(0,0,884,648),Color("101f32"))
    label(28,34,"LIVS    /    "+lab.BUILD+"     +     ANATOMY",13,MINT)
    label(28,72,"Thigh sections",26)
    label(287,69,"AT REST    /    "+("LEFT" if side=="L" else "RIGHT")+"    /    "+("LOW" if lab.people[0].far_view else "FULL"),14,MUTED)
    for j in LEVELS.size():
        var x=539+63*j
        var on=j==level
        draw_rect(Rect2(x,39,58,35),MINT if on else Color("223851"))
        label(x+10,62,"%d%%"%roundi(LEVELS[j]*100),15,Color("102136") if on else TEXT)
    label(541,28,"HIP   >   KNEE",12,MUTED)
    for i in 2:
        var actor=lab.people[i]
        var data=section(actor)
        var x=24+424*i
        draw_rect(Rect2(x,96,412,414),Color("1b3047"))
        draw_rect(Rect2(x,96,412,3),MINT if lab.who==i else Color("3b546b"))
        label(x+16,124,actor.sex+"    /    QUADS   %+.2f"%actor.val("Quadriceps"),15)
        label(x+230,124,"FAT   %+.2f"%actor.val("Fat"),14,MUTED)
        var mid=Vector2(x+206,303)
        draw_line(mid-Vector2(0,161),mid+Vector2(0,136),Color("37516b"))
        draw_line(mid-Vector2(181,0),mid+Vector2(181,0),Color("37516b"))
        label(x+17,155,"ANT",11,MUTED)
        label(x+365,292,"LAT",11,MUTED)
        if data.size()!=11:
            label(x+16,205,"Incomplete section   "+str(data.keys()),12)
            continue
        paint(data.Skin,mid,Color("ebcfaf"))
        paint(data.Subcutis,mid,Color("eab951"))
        paint(data.Deep,mid,Color("423451"))
        for j in NAMES.size():paint(data[NAMES[j]],mid,Color(INK[j]))
        paint(data.Femur,mid,Color("fffbeb"))
        var sizes={}
        for k in data:sizes[k]=data[k].area/100.
        sizes.Support=sizes.Subcutis-sizes.Deep
        sizes.Quad=sizes.RF+sizes.VI+sizes.VL+sizes.VM
        metrics.append(sizes)
        for j in 4:
            var col=x+15+j*99
            label(col,458,NAMES[j],13,Color(INK[j]))
            label(col+25,458,"%.1f"%sizes[NAMES[j]],15)
        label(x+15,491,"Quad   %.1f"%sizes.Quad,15,MINT)
        label(x+142,491,"Support   %.1f"%sizes.Support,15,Color("f1c56a"))
        label(x+290,491,"Skin   %.1f"%sizes.Skin,15)
    var names=["Rectus femoris","Intermedius","Lateralis","Medialis","Adductors","Medial ham.","Lateral ham."]
    var left=28
    for j in 7:
        draw_circle(Vector2(left+5,540),5,Color(INK[j]))
        label(left+18,545,names[j],14)
        left+=[147,127,103,100,121,124,105][j]
    label(28,582,"Section area   /   cm²       •       Skin = enclosed area       •       Both thighs shown lateral side right",15,MUTED)
    draw_line(Vector2(28,613),Vector2(102,613),TEXT,2.)
    for x in [28,102]:draw_line(Vector2(x,609),Vector2(x,617),TEXT,2.)
    label(114,618,"50 mm",14)
    label(247,618,"Left / Right   Slice          8   Switch side          N   Detail          6   Close",15,MINT)
