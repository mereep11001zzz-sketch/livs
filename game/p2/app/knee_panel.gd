extends Control
# In material coordinates, keep the same triangles for the entire pose sequence.
var room
var angle_id=0
var side="L"
var cache=[{},{}]
var readings=[[],[]]
const INK=Color("e2edf5")
const SUB=Color("98afc8")
const MINT=Color("75ebca")
const SUN=Color("ffc581")
func text_at(x,y,s,size=14,color=INK):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,size,color)

func patch(a):
    var lod=int(a.far_view)
    var faces=a.library[a.sex][lod+1][0][Mesh.ARRAY_INDEX]
    var rest=a.orig[lod]
    var origin=a.rest["Shin"+side]
    var band=[[],[]]
    var area=[0.,0.]
    var active={}
    for j in range(0,faces.size(),3):
        var u=faces[j]
        if absf(rest[u].y-origin.y)>.165:continue
        var v=faces[j+1]
        var w=faces[j+2]
        var p=(rest[u]+rest[v]+rest[w])/3.-origin
        if absf(p.x)>.036 or absf(p.y)>.062 or absf(p.z)<.018:continue
        var zone=int(p.z<0.)
        band[zone].append(Vector3i(u,v,w))
        active[u]=true;active[v]=true;active[w]=true
        area[zone]+=(rest[v]-rest[u]).cross(rest[w]-rest[u]).length()
    return {"mesh":a.body.mesh,"side":side,"tri":band,"area":area,"vertices":active.keys()}

func measure():
    for j in 2:
        var a=room.people[j]
        if not a.visible:continue
        var c=cache[j]
        if c.get("mesh")!=a.body.mesh or c.get("side")!=side:
            c=patch(a)
            cache[j]=c
        var tr=a.transforms()
        var pos={}
        for id in c.vertices:pos[id]=a.deform(id,tr)
        var ratios=[0.,0.]
        for k in 2:
            for t in c.tri[k]:
                ratios[k]+=(pos[t.y]-pos[t.x]).cross(pos[t.z]-pos[t.x]).length()
            ratios[k]/=c.area[k]
        readings[j]=ratios
    queue_redraw()

func _draw():
    draw_rect(Rect2(0,0,267,454),Color("101e2e"))
    text_at(20,24,("LEFT" if side=="L" else "RIGHT")+"    /    "+["Profile","Oblique","Front"][angle_id],16,MINT)
    text_at(20,50,"8   Side     T   View     L   Layers")
    text_at(20,85,"ROTATION    /    Relative to thigh",13,SUB)
    text_at(54,111,"Knee",14,SUB)
    text_at(126,111,"Patella",14,SUN)
    text_at(204,111,"mm",14,SUB)
    for j in 2:
        var a=room.people[j]
        var y=138+24*j
        text_at(20,y,a.sex,15,MINT if room.who==j else INK)
        if not a.visible:continue
        var d=preload("res://knee_track.gd").measure(a,side)
        text_at(54,y,"%4.1f°"%d[0],15)
        text_at(126,y,"%4.1f°"%d[1],15,SUN)
        text_at(204,y,"%4.1f"%d[2],15)
    text_at(20,188,"mm   Apex to tibial tuberosity",13,SUB)
    draw_line(Vector2(20,204),Vector2(247,204),Color("405668"))
    text_at(20,230,"SKIN AREA    /    Change from rest",13,SUB)
    text_at(55,255,"Front",14,SUB)
    text_at(153,255,"Back",14,SUB)
    for j in 2:
        var y=279+j*34
        text_at(20,y,room.people[j].sex,15,MINT if room.who==j else INK)
        if not room.people[j].visible or readings[j].is_empty():continue
        for k in 2:
            var x=55+98*k
            var delta=100.*(readings[j][k]-1.)
            var ink=SUN if delta>.05 else MINT if delta<-.05 else INK
            text_at(x,y,"%+.1f%%"%(0. if absf(delta)<.05 else delta),15,ink)
            draw_rect(Rect2(x,y+5,77,3),Color("405668"))
            var extent=clampf(delta,-38.,38.)
            draw_rect(Rect2(x+38+minf(extent,0.),y+5,absf(extent),3),ink)
            draw_line(Vector2(x+38,y+3),Vector2(x+38,y+10),SUB)
    text_at(20,356,"W   Walk / stop     N   Near / far")
    text_at(20,382,"6   Speed     /    "+["1x","0.25x","Paused"][room.cadence],14,SUN)
    text_at(20,409,"Tab   M / F          V   Pair / Solo")
    text_at(20,434,"[  ]   Parameter      −  +   Edit")
