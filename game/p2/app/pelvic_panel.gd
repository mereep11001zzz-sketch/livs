extends Control
# Measure the actual posed tendon rims against their triangles on the pelvis.
# No picking rays or distances to a joint centre.
var side="L"
var angle_id=0
var skin=false
var paint=false
var regions=[preload("res://skin_patch.gd").new(),preload("res://skin_patch.gd").new()]
func clear_surface():
    for region in regions:region.hide()
    skin=false
    paint=false
var lab
var readings=[]
const TEAL=Color("82e6cc")
const PEACH=Color("ffb483")
const VIOLET=Color("ccb0ff")
const TYPE=Color("eaf1ff")

static func vertex(a,k,j,tr):
    var p=a.section_vertices[k][j]+a.thigh_fit.offset(k,j)
    var out=Vector3.ZERO
    for z in range(j*4,j*4+4):out+=(tr[a.idx[k][z]]*p)*a.wts[k][z]
    return out

static func sample(a,side):
    a.ensure_tissues()
    var tr=a.transforms()
    var values={}
    var leg=a.pivot("Thigh"+side)
    var axis=a.pivot("Root").basis.inverse()*leg.basis.y
    values.hip=rad_to_deg(atan2(-axis.z,axis.y))
    for patch in a.meta.thigh.anchors:
        if patch.side!=side:continue
        var face=[]
        for j in patch.face:face.append(vertex(a,2,int(j),tr))
        var peak=0.
        var end=Vector3.ZERO
        var belly=Vector3.ZERO
        var n=int(patch.count)
        for j in n:
            var point=vertex(a,3,int(patch.first)+j,tr)
            var target=Vector3.ZERO
            for f in 3:target+=face[f]*patch.weights[j][f]
            peak=maxf(peak,1000.*target.distance_to(point))
            end+=point/n
            belly+=vertex(a,3,int(patch.first)+3*n+j,tr)/n
        values[patch.name]={"gap":peak,"span":1000.*end.distance_to(belly),"marker":end}
    return values

func measure():
    readings.clear()
    for i in 2:
        var a=lab.people[i]
        if skin:readings.append(regions[i].sample(a,paint))
        else:readings.append(sample(a,side))
    queue_redraw()

func text_at(pos,s,px=15,ink=TYPE):
    draw_string(ThemeDB.fallback_font,pos,s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,ink)

func _draw():
    if readings.size()!=2:return
    if skin:
        draw_skin()
        return
    draw_rect(Rect2(0,0,884,69),Color("102136"))
    text_at(Vector2(22,28),"LIVS    /    "+lab.BUILD+"       •       PELVIC ATTACHMENTS",15,TEAL)
    text_at(Vector2(22,53),"Rectus femoris",15,PEACH)
    text_at(Vector2(166,53),"Adductor group",15,VIOLET)
    text_at(Vector2(536,28),("LEFT" if side=="L" else "RIGHT")+"     /     "+["FRONT","MEDIAL","SIDE"][angle_id],14)
    text_at(Vector2(536,53),"8  Side     T  Angle     L  Skin     9  Exit",15,TEAL)
    draw_rect(Rect2(0,536,884,112),Color("102136"))
    for i in 2:
        var x=25+434*i
        var values=readings[i]
        var a=lab.people[i]
        text_at(Vector2(x,561),a.sex+"     /     HIP   %+.1f°"%values.hip,16)
        text_at(Vector2(x+174,561),"RIM  /  MAX OFFSET     SPAN",12,TEAL)
        for j in 2:
            var k=["RF","Add"][j]
            var v=values[k]
            var ink=PEACH if j==0 else VIOLET
            var y=590+30*j
            text_at(Vector2(x,y),"Rectus femoris" if j==0 else "Adductor group",15,ink)
            text_at(Vector2(x+174,y),"%.3f mm"%v.gap,15)
            text_at(Vector2(x+307,y),"%.1f mm"%v.span,15)
            var q=lab.cam.unproject_position(a.to_global(v.marker))
            if q.y<84 or q.y>519:continue
            var target=q+Vector2(50 if j==0 else -60,-39 if j==0 else 35)
            draw_line(q,target,ink,1.4,true)
            draw_circle(q,5.,Color("111e32"))
            draw_circle(q,3.3,ink)
            draw_rect(Rect2(target-Vector2(17,12),Vector2(35,24)),Color("102136"))
            text_at(target-Vector2(11, -5),k,13,ink)

func draw_skin():
    draw_rect(Rect2(0,0,884,69),Color("102136"))
    text_at(Vector2(22,28),"LIVS   /   "+lab.BUILD+"      •      HIP SURFACE",15,TEAL)
    text_at(Vector2(22,52),"Triangle area relative to rest",15)
    for i in 156:
        var x=308+i
        draw_line(Vector2(x,19),Vector2(x,35),regions[0].ramp(.42+i*.94/155.),1.)
    text_at(Vector2(306,53),"42%",13)
    text_at(Vector2(384,53),"100%",13)
    text_at(Vector2(436,53),"136%",13)
    text_at(Vector2(527,29),"L   Attachments     M   Map     N   Detail",15,TEAL)
    text_at(Vector2(527,53),"T   Angle     ,  .   Step     9   Exit",14)
    draw_rect(Rect2(0,536,884,112),Color("102136"))
    for i in 2:
        var x=25+434*i
        var sample=readings[i]
        text_at(Vector2(x,561),lab.people[i].sex+"    /    "+("LOW" if sample.lod else "FULL")+"      •      "+str(sample.faces)+" faces",16,TEAL)
        text_at(Vector2(x,590),"Area    %.1f%%   –   %.1f%%"%[100.*sample.min_area,100.*sample.max_area],16)
        text_at(Vector2(x,620),"Max fold   %.1f°       Above 90°   %d"%[sample.max_angle,sample.over90],15)
