extends Control
# All four surfaces are attached to the head/atlas side of the C1 joint.
# Read the two facing caps of the posed mesh, before camera projection.
var lab
var detail=false
var samples=[]
var saved=[]
var log
var axis=0

func open():
    saved=[lab.pair,lab.view,lab.layer,lab.orbit,lab.zoom]
    lab.view=4
    lab.pair=true
    detail=false
    axis=0
    lab.zoom=1.
    lab.orbit=0.
    show()
    set_surface(false)

func close():
    hide()
    lab.pair=saved[0]
    lab.view=saved[1]
    lab.layer=saved[2]
    lab.orbit=saved[3]
    lab.zoom=saved[4]
    for a in lab.people:a.set_layer(lab.layer)
    lab.wardrobe()

func set_surface(skin):
    lab.layer=0 if skin else 1
    for a in lab.people:
        a.ensure_tissues()
        a.set_layer(lab.layer)
        if a.hair:a.hair.hide()

func angle():
    return ([PI,2.32,1.57,0.] if detail else [0.,.74,PI*.5,PI])[axis]+lab.orbit

func caps(a):
    a.ensure_tissues()
    var data=a.meta.cranium
    var pts=a.section_vertices[2]
    var tr=a.pivot("Head")
    tr.origin-=tr.basis*a.rest.Head
    var pairs=[]
    for side in ["L","R"]:
        var indices=data[side]
        var u=Vector3.ZERO
        var v=Vector3.ZERO
        for j in 14:
            u+=pts[int(indices[0])+j]
            v+=pts[int(indices[1])+j]
        pairs.append([tr*(u/14.),tr*(v/14.)])
    return pairs

func center(a):
    var p=caps(a)
    return a.to_global((p[0][0]+p[1][0])*.5)

func measure():
    samples=[]
    for a in lab.people:
        var idx=a.pivot("Neck").basis.inverse()
        var head=a.pivot("Head")
        var turns=[]
        if a.hair:a.hair.hide()
        for b in [head,a.pivot("Cervical")]:
            var dir=idx*b.basis.z
            turns.append(rad_to_deg(atan2(dir.x,dir.z)))
        var gaps=[]
        for p in caps(a):
            var delta=a.global_transform.basis*(p[0]-p[1])
            var normal=(a.global_transform.basis*head.basis).inverse().transposed().y.normalized()
            gaps.append(delta.dot(normal)*1000.)
        var jaw=(head.affine_inverse()*a.pivot("Mandible")).basis.get_euler().x
        samples.append({"sex":a.sex,"lod":int(a.far_view),"turn":turns,"jaw":maxf(0.,rad_to_deg(jaw)),"gap_mm":gaps})
    queue_redraw()

func line(x,y,txt,pt=15,color="e3edf5"):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),txt,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,Color(color))

func _draw():
    if samples.size()!=2:return
    draw_rect(Rect2(0,0,744,54),Color("172c3e"))
    line(20,23,"OCCIPUT   /   ATLAS" if detail else "HEAD   /   NECK",16,"79e2c5")
    line(224,23,"Home   Exit      M   Focus      T   Angle      L   Surface      N   LOD",14)
    line(20,44,"C1 joint spacing at both facet centres     /     millimetres",13,"b6cfdd")
    draw_rect(Rect2(0,547,884,101),Color("112638"))
    draw_line(Vector2(442,558),Vector2(442,636),Color("355368"))
    for i in 2:
        var x=26+442*i
        var m=samples[i]
        line(x,573,"%s    /    %s    •    %s"%[m.sex,"LOD 1" if m.lod else "LOD 0","SKIN" if lab.layer==0 else "BONE"],15,"7be5c7")
        line(x,600,"C1    L   %.3f mm       R   %.3f mm"%m.gap_mm,17)
        line(x,629,"Head   %+.1f°       C2   %+.1f°       Jaw   %.1f°"%[m.turn[0],m.turn[1],m.jaw],15,"ffcc8c")

func snapshot(event,last):
    if not visible:return
    event.cranial={"readings":samples.duplicate(true),"detail":detail,"angle":axis}
    if not last and not event.stage.begins_with("motion-"):return
    for a in lab.people:
        var tag=a.sex+str(int(a.far_view))
        var stem="%s-%04d"%[tag,event.n]
        var digest=preload("res://thigh_probe.gd").produce(a,lab.folder,stem)
        log.store_line(JSON.stringify({"rig":tag,"stem":stem,"digest":digest,"step":event.n,"profile":event.stage,"parameters":a.options}))
        log.flush()

func sample():
    lab.neutral()
    lab.who=0
    lab.pair=true
    lab.hair_id=[0,0]
    lab.wardrobe()
    lab.tap(KEY_F6)
    lab.both(KEY_0)
    log=FileAccess.open(lab.folder.path_join("models.jsonl"),FileAccess.WRITE)
    lab.tap(KEY_HOME)
    lab.tap(KEY_L)
    await lab.record("skin",22)
    lab.tap(KEY_L)
    await lab.record("front",24)
    for label in ["oblique","side","back"]:
        lab.tap(KEY_T)
        await lab.record(label,22)
    lab.tap(KEY_T)
    lab.tap(KEY_T)
    lab.tap(KEY_J)
    await lab.record("motion-open",20)
    lab.tap(KEY_J)
    await lab.record("motion-shut",18)
    lab.tap(KEY_M)
    await lab.record("atlas",23)
    lab.tap(KEY_T)
    await lab.record("facet",19)
    lab.tap(KEY_Q)
    await lab.record("motion-yaw",43)
    lab.tap(KEY_Q)
    await lab.record("motion-return",15)
    lab.tap(KEY_M)
    lab.tap(KEY_L)
    lab.tap(KEY_J)
    lab.tap(KEY_B)
    await lab.record("motion-blink",19)
    lab.tap(KEY_J)
    await lab.record("motion-rest",15)
    lab.tap(KEY_N)
    for name in ["Jaw","NeckWidth"]:
        for i in 2:
            lab.change(name,-1.)
            lab.tap(KEY_TAB)
    await lab.record("narrow",16)
    lab.tap(KEY_L)
    lab.tap(KEY_T)
    lab.tap(KEY_J)
    lab.tap(KEY_Q)
    await lab.record("motion-turn-low",40)
    lab.tap(KEY_J)
    lab.tap(KEY_Q)
    await lab.record("motion-idle-low",14)
    lab.tap(KEY_M)
    await lab.record("atlas-low",19)
    lab.tap(KEY_HOME)
    lab.both(KEY_0)
    await lab.record("exit",10)
    log.close()
