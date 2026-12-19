extends Control
# Reference-space sections of the exact buffers used by MeshInstance3D.
# Clipping the display is separate from the numerical collision tests.
const PAPER=Color("102136")
const GRID=Color("233951")
const TYPE=Color("e2edf9")
const SEA=Color("78e6cb")
const PENS=[Color("ecdebe"),Color("ef806b"),Color("f4bf56"),Color("8be5dd")]
var people
var build_id
var font=ThemeDB.fallback_font
func tag(x,y,title,color=TYPE,px=15):
    draw_string(font,Vector2(x,y),title,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)
func traces(mesh,index,cut,origin,box,scale_px,ink,thickness):
    var v=mesh[Mesh.ARRAY_VERTEX]
    var t=mesh[Mesh.ARRAY_INDEX]
    var line=PackedVector2Array()
    for i in range(0,t.size(),3):
        var a=v[t[i]]
        var b=v[t[i+1]]
        var c=v[t[i+2]]
        if (a[index]<cut)==(b[index]<cut) and (b[index]<cut)==(c[index]<cut):continue
        var pts=[a,b,c]
        var edges=[]
        for j in 3:
            var p=pts[j]
            var q=pts[(j+1)%3]
            if (p[index]<cut)==(q[index]<cut):continue
            var d=p.lerp(q,(cut-p[index])/(q[index]-p[index]))
            edges.append(origin+(Vector2(d.x,-d.z) if index==1 else Vector2(d.z,-d.y))*scale_px)
        if edges.size()!=2:continue
        var start=edges[0]
        var end=edges[1]
        for axis in 2:
            start[axis]=clampf(start[axis],box.position[axis],box.end[axis])
            end[axis]=clampf(end[axis],box.position[axis],box.end[axis])
        if start.distance_squared_to(end)<.001:continue
        if (start.x==end.x and start.x in [box.position.x,box.end.x]) or (start.y==end.y and start.y in [box.position.y,box.end.y]):continue
        line.append(start)
        line.append(end)
    if not line.is_empty():draw_multiline(line,ink,thickness,true)
var arm_mode=false
func _draw():
    for a in people:a.ensure_tissues()
    if arm_mode:
        preload("res://arm_chart.gd").plot(self)
        return
    var bounds=Rect2(0,0,884,648)
    draw_rect(bounds,PAPER)
    tag(24,35,"L I V S     /     REST SECTIONS",SEA,17)
    tag(773,35,build_id,SEA,16)
    var xp=308
    for k in 4:
        draw_line(Vector2(xp,30),Vector2(xp+15,30),PENS[k],3.)
        tag(xp+21,35,["Bone","Muscle","Support","Skin"][k],TYPE,14)
        xp+=98
    for j in 2:
        var a=people[j]
        var x=20+434*j
        var lod=int(a.far_view)
        var height=a.profile_height(1.294 if j==0 else 1.235)
        var side=.062 if j==0 else .054
        tag(x,72,("M" if j==0 else "F")+"   /   Horizontal     %.0f mm"%(height*1000.),SEA)
        tag(x+339,72,"LOD "+str(lod))
        tag(x,316,"Vertical     +%.0f mm"%(side*1000),SEA)
        tag(x+309,316,"Front   →",TYPE,14)
        var areas=[Rect2(x,85,408,199),Rect2(x,329,408,260)]
        var center=[Vector2(x+204,277),Vector2(x+171,329+1.47*600)]
        var buffers=[]
        for k in [2,3,4,lod]:buffers.append(a.meshes[k].mesh.surface_get_arrays(0))
        for z in 2:
            var box=areas[z]
            var u=[900.,600.][z]
            draw_rect(box,Color("142942"))
            for d in 2:
                var pos=box.position
                for i in range(1,20):
                    pos[d]=box.position[d]+i*u*.05
                    if pos[d]>=box.end[d]:break
                    var end=pos
                    end[1-d]=box.end[1-d]
                    draw_line(pos,end,GRID)
            var axis=1-z
            var cut=height if z==0 else side
            traces(a.library[a.sex][1+lod][0],axis,cut,center[z],box,u,Color("587392"),1.4)
            for k in 4:traces(buffers[k],axis,cut,center[z],box,u,PENS[k],1.8 if k==3 else 1.25)
    tag(22,626,"50 mm grid    /    dim line = rest reference    /    local coordinates before pose and height",Color("a9bfd7"),14)
    tag(759,626,"Z   Return",SEA)
