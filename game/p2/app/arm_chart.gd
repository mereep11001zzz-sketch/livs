extends RefCounted
# Left arm, normal to each segment's own axis. Each polygon is traced
# by shared triangle edges. No convex hulls or gap filling.
const SCALE=1580.
const NAVY=Color("0a1728")
const FLESH=[Color("ee9480"),Color("c96258"),Color("e67a66"),Color("b44d54"),Color("efac96")]
static func slices(ar,lo,hi,o,axis,x,y):
    var v=ar[0]
    var tri=ar[Mesh.ARRAY_INDEX]
    var pts={}
    var links={}
    for i in range(0,tri.size(),3):
        var a=tri[i]
        if a<lo or a>=hi or v[a].distance_squared_to(o)>.017:continue
        var b=tri[i+1]
        var c=tri[i+2]
        var da=(v[a]-o).dot(axis)
        if (da<0)==((v[b]-o).dot(axis)<0) and (da<0)==((v[c]-o).dot(axis)<0):continue
        var edge=[]
        for k in 3:
            var u=tri[i+k]
            var w=tri[i+(k+1)%3]
            var du=(v[u]-o).dot(axis)
            var dw=(v[w]-o).dot(axis)
            if (du<0)==(dw<0):continue
            var key=Vector2i(mini(u,w),maxi(u,w))
            if not pts.has(key):
                var h=v[u].lerp(v[w],du/(du-dw))-o
                pts[key]=Vector2(h.dot(x),-h.dot(y))*SCALE
                links[key]=[]
            edge.append(key)
        if edge.size()==2:
            links[edge[0]].append(edge[1])
            links[edge[1]].append(edge[0])
    var result=[]
    for start in links.keys():
        if not links.has(start):continue
        var points=PackedVector2Array()
        var node=start
        var prev=null
        var reach=0.
        while links.has(node):
            var path=links[node]
            links.erase(node)
            if path.size()!=2:break
            var p=pts[node]
            reach=maxf(reach,p.length())
            if not points.size() or p.distance_squared_to(points[-1])>.0001:points.append(p)
            var nxt=path[1] if path[0]==prev else path[0]
            prev=node
            node=nxt
        if node==start and points.size()>2 and reach<=129:result.append(points)
    return result
static func area(poly):
    var total=0.
    for i in poly.size():total+=poly[i-1].cross(poly[i])
    return absf(total)
static func paint(chart,ar,paths,kind,o,d,x,y,origin,layer):
    var lo=0
    var hi=ar[0].size()
    if layer:
        var local=paths.filter(func(a):return a[1]=="L" and int(a[2])==kind)
        lo=int(local[0][3])
        hi=int(local[-1][4])
    var num=0
    var contours=slices(ar,lo,hi,o,d,x,y)
    if layer==4:contours.sort_custom(func(a,b):return area(a)>area(b))
    for poly in contours:
        if not layer and not Geometry2D.is_point_in_polygon(Vector2.ZERO,poly):continue
        for i in poly.size():poly[i]+=origin
        var ink=chart.SEA
        if layer:
            var fill=chart.PENS[0]
            if layer==3:fill=FLESH[num%FLESH.size()]
            elif layer==4:fill=chart.PENS[2] if num==0 else NAVY
            if Geometry2D.triangulate_polygon(poly).size()>0:chart.draw_colored_polygon(poly,fill)
            ink=NAVY
        poly.append(poly[0])
        chart.draw_polyline(poly,ink,1.15 if layer else 2.,true)
        num+=1
static func plot(chart):
    chart.draw_rect(Rect2(0,0,884,648),chart.PAPER)
    chart.tag(22,33,"L I V S    /    LEFT ARM",chart.SEA,17)
    chart.tag(778,33,chart.build_id,chart.SEA,16)
    for k in 4:
        var xx=286+104*k
        chart.draw_line(Vector2(xx,28),Vector2(xx+14,28),chart.PENS[k],4.)
        chart.tag(xx+21,33,["Bone","Muscle","Support","Skin"][k],chart.TYPE,14)
    for row in 2:
        var a=chart.people[row]
        var ids=[4,3,2,int(a.far_view)]
        var arrays=ids.map(func(id):return a.meshes[id].mesh.surface_get_arrays(0))
        for col in 3:
            var kind=int(col==2)
            var start=a.rest.ForeL if kind else a.rest.ArmL
            var end=a.rest.HandL if kind else a.rest.ForeL
            var o=start.lerp(end,[.34,.56,.45][col])
            var d=(end-start).normalized()
            var x=Vector3.BACK.cross(d).normalized()
            var y=d.cross(x)
            var origin=Vector2(155+287*col,212+262*row)
            if row==0:chart.tag(origin.x-76,67,["Upper arm    •    34%","Upper arm    •    56%","Forearm    •    45%"][col],chart.TYPE,15)
            chart.draw_rect(Rect2(origin-Vector2(138,128),Vector2(276,256)),NAVY)
            for i in range(-4,5):
                var tick=i*SCALE*.02
                chart.draw_line(origin+Vector2(tick,-127),origin+Vector2(tick,127),chart.GRID)
                chart.draw_line(origin+Vector2(-137,tick),origin+Vector2(137,tick),chart.GRID)
            chart.tag(origin.x-126,origin.y-101,a.sex,chart.SEA,17)
            for k in 4:
                var paths=a.meta.arm_paths[["Support","Muscle","Structure"][k]] if k<3 else []
                paint(chart,arrays[k],paths,kind,o,d,x,y,origin,ids[k] if k<3 else 0)
    chart.tag(22,631,"Rest    /    Front ↑       Lateral →       Grid 20 mm",chart.TYPE,14)
    chart.tag(566,631,"LOD "+str(int(chart.people[0].far_view))+"     •     N   Detail      F   Return",chart.SEA,14)
