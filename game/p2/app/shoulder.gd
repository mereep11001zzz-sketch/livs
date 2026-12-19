extends Control
# Shoulder inspection, projected from the same deformed edge endpoints as the measurements.
var lift_deg=0.
var room
var edges=false
var lines=[]
var values=[]
var ids=[]
var vertices={}
var metrics=[]
var font=ThemeDB.fallback_font
var series=[]
const PAPER=Color("102034f7")
const TEXT=Color("e6f3fc")
const MINT=Color("7de3ca")
const WARM=Color("ffac72")
const COOL=Color("84b8ff")
func ink(x,y,s,px=14,color=TEXT):
    draw_string(font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)
func start(lab):
    room=lab
    series.clear()
    lab.chart.hide()
    lab.measured=false
    lab.orbit=0.
    lab.zoom=1.
    edges=false
    show()
func layout():
    var a=room.people[room.who]
    for person in room.people:person.visible=person==a
    for label in room.labels:label.hide()
    room.room_title.hide()
    if not room.grasp:room.piece.hide()
    room.markers.hide()
    var shoulder=a.to_global(a.pivot("ArmL").origin)
    var elbow=a.to_global(a.pivot("ForeL").origin)
    lift_deg=rad_to_deg((elbow-shoulder).angle_to(Vector3.DOWN))
    var center=shoulder+Vector3(.02,-.075,0)
    var angle=.24+room.orbit
    room.cam.position=center+Vector3(sin(angle),.025,cos(angle))*3.
    room.cam.look_at(center)
    room.cam.size=.624*room.zoom
    room.cam.h_offset=room.cam.size*134/648
    room.active.text="SHOULDER    /    "+a.sex+"     ·     "+str(int(a.far_view))
    room.status.text="M   Edges       S   Return"
    room.action.text="L  Layer      N  LOD      R  Raise" if not room.grasp else "K  Carry       G  Release"
    var lod=int(a.far_view)
    if not a.test_edges.has(lod):a.strain()
    ids=a.test_edges[lod].axilla
    var fk=a.transforms()
    values=[]
    lines=[]
    vertices={}
    for pair in ids:
        for j in [pair.x,pair.y]:
            if not vertices.has(j):vertices[j]=a.deform(j,fk)
        var x=vertices[pair.x]
        var y=vertices[pair.y]
        var ratio=x.distance_to(y)/a.orig[lod][pair.x].distance_to(a.orig[lod][pair.y])
        values.append(ratio)
        if edges:
            lines.append([room.cam.unproject_position(a.to_global(x)),room.cam.unproject_position(a.to_global(y)),ratio])
    values.sort()
    var n=values.size()
    metrics=[n,values[0],values[int(.05*n)],values[int(.95*n)],values[-1]]
    if series.size()>=144:series.pop_front()
    series.append(Vector2(metrics[2],metrics[3]))
    queue_redraw()
func _draw():
    for seg in lines:
        var color=WARM if seg[2]>1.15 else COOL if seg[2]<.85 else MINT
        draw_line(seg[0],seg[1],Color(color,.83),1.35,true)
    if values.is_empty():return
    draw_rect(Rect2(20,45,206,35),PAPER)
    ink(32,68,"LEFT ARM    /    %5.1f°"%lift_deg,16,MINT)
    draw_rect(Rect2(20,457,293,171),PAPER)
    draw_rect(Rect2(20,457,3,171),MINT)
    ink(36,481,"AXILLA    /    EDGE LENGTH",14,MINT)
    ink(235,481,str(metrics[0])+" edges",12)
    ink(36,511,"P05   %.2f×"%metrics[2],17,COOL)
    ink(176,511,"P95   %.2f×"%metrics[3],17,WARM)
    for tick in [.75,1.,1.5]:
        var y=roundf(594.-(tick-.5)*61.)
        draw_line(Vector2(36,y),Vector2(250,y),Color("425873"),1.)
        ink(258,y+4,"%.2f"%tick,11)
    for i in range(1,series.size()):
        for k in 2:
            var x=250.-(series.size()-i-1)*1.48
            var p=Vector2(x-1.48,594.-(clampf(series[i-1][k],.5,1.65)-.5)*61.)
            var q=Vector2(x,594.-(clampf(series[i][k],.5,1.65)-.5)*61.)
            draw_line(p,q,COOL if k==0 else WARM,1.9,true)
    ink(36,615,"Rest  1.00×         Last 144 frames",13)
func capture(event):
    event.edges=edges
    event.lift_deg=lift_deg
    var a=room.people[room.who]
    event.elbow=room.triple(a.to_global(a.pivot("ForeL").origin))
    event.axilla=metrics
    event.gait=room.people[room.who].gait
    event.shoulder=true
    event.angle=room.orbit
    var pts=PackedVector3Array()
    for pair in ids:
        pts.append(vertices[pair.x])
        pts.append(vertices[pair.y])
    var f=FileAccess.open(room.folder.path_join("%04d.edge"%event.n),FileAccess.WRITE)
    f.store_buffer(pts.to_byte_array())
    f.close()
