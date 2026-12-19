extends Node3D

const Actor=preload("res://actor.gd")
const BUILD="P2.02"
const VIEWS=["FRONT","PROFILE","BACK","3/4","FACE","HAND","FEET","EAR","GRIP"]
const LAYERS=["Surface","Bone","Muscle","Support"]
var people=[]
var cam=Camera3D.new()
var view=0
var who=0
var pair=true
var orbit=0.0
var zoom=1.0
var layer=0
var ui=CanvasLayer.new()
var panel
var status
var active
var editor
var action
var frame=0
var t=0.0
var labels=[]
var folder=OS.get_environment("LIVS_P2_CAPTURE")
var capture=OS.get_environment("LIVS_P2_SUITE")
var controls=["Height","Femur","Shoulders","Pelvis","RibDepth","Biceps","Deltoid","Pectoral","Lat","Abdominal","Glute","Quadriceps","NeckWidth","Fat","Distribution","Chest","ChestHeight","Skull","Jaw","Cheek","Ear","Lid","Brow","Nose","Lip","Hand","Digits","FootWidth","Toes","Posture","Age"]
var param=0
var modes={}
var blend={}
var blink=0.0
var hair_id=[0,0]
var light
var body_color="e1bda5"
var metric=[]
var note="Ready"
var start=0
var rig_frame=0
func _ready():
    add_child(cam)
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.make_current()
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("23394f")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("dbebff")
    env.ambient_light_energy=.52
    cam.environment=env
    for i in 2:
        var lamp=DirectionalLight3D.new()
        lamp.rotation_degrees=Vector3(-43,32,0) if i==0 else Vector3(-22,199,0)
        lamp.light_energy=.68 if i==0 else .40
        lamp.light_color=Color("ffeddc" if i==0 else "a7ddff")
        add_child(lamp)
    for i in range(-16,17):
        for n in 2:
            block(Vector3(12,.001,.002) if n==0 else Vector3(.002,.001,12),Vector3(0,-.002,i*.25) if n==0 else Vector3(i*.25,-.002,0),"395368" if i%4==0 else "2c4559")
    for tag in ["M","F"]:
        var a=Actor.new()
        add_child(a)
        people.append(a)
        a.setup(tag)
    build_panel()
    init_test()
func block(d,pos,c):
    var m=MeshInstance3D.new()
    var box=BoxMesh.new()
    box.size=d
    m.mesh=box
    m.position=pos
    add_child(m)
    var mat=StandardMaterial3D.new()
    mat.albedo_color=Color(c)
    mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    m.material_override=mat
    return m
func box_ui(x,y,w,h,c):
    var b=ColorRect.new()
    b.color=Color(c)
    b.position=Vector2(x,y)
    b.size=Vector2(w,h)
    b.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ui.add_child(b)
    return b
func label(x,y,s,size=15,c="e6f0f6"):
    var l=Label.new()
    ui.add_child(l)
    l.position=Vector2(x,y)
    l.text=s
    l.add_theme_font_size_override("font_size",size)
    l.add_theme_color_override("font_color",Color(c))
    return l
func build_panel():
    add_child(ui)
    box_ui(884,0,268,648,"101e2e")
    box_ui(884,0,1,648,"405668")
    box_ui(20,18,5,25,"69e5c1")
    label(36,18,"L I V S    /    FIGURE ROOM",17)
    label(776,18,BUILD,17,"74e6c6")
    active=label(906,23,"",19,"75ebca")
    status=label(906,59,"",14)
    var y=108
    for line in ["01    CAMERA","F2–5    Front · Side · Back · 3/4","F6–9    Face · Hand · Feet · Ear","Drag R  Orbit     Wheel  Zoom","Space   Reset       V   Pair / Solo","02    FORM","L   Layer       N   Near / Far","[  ]   Parameter       −  +   Edit","0   Neutral       Y   Hair     U   Alpha","03    MOTION","W   Walk      C   Squat     R   Raise","T   Twist      H   Fist       Q   Turn","B   Blink      J   Jaw        G   Grasp","K   Carry     F1  Grip view","04    PROFILE","F10   Save    F11   Load    Esc   Exit"]:
        var heading=line.begins_with("0") and line[1]!=" "
        if heading:
            box_ui(906,y-5,222,1,"345062")
            y+=3
        label(906,y,line,14 if not heading else 13,"76dfc5" if heading else "d3e0ea")
        y+=25
    editor=label(906,539,"",15,"ffca83")
    action=label(906,594,"",14)
    for i in 2:labels.append(label(100+i*420,605,"",14,"b2cedb"))
func layout():
    var angle=[0.0,PI*.5,PI,PI*.25,.08,1.42,.05,1.24,.13][view]+orbit
    var span=[2.23,2.23,2.23,2.23,.55,.48,.66,.5,.53][view]*zoom
    if pair and view<4:span*=1+.42*blend[KEY_R]
    var focus=[.91,.91,.91,.91,1.60,.9,.117,1.6,1.04][view]
    var focal=Vector3(0,focus,0)
    var axis=Vector3(cos(angle),0,-sin(angle))
    for i in 2:
        var a=people[i]
        a.visible=pair or i==who
        a.position.x=0;a.position.z=0
        var center=Vector3.ZERO
        if view==6:a.position.z=-.048
        if view==5:center=a.to_global(a.pivot("HandL").origin)+Vector3(0,-.106,0)
        if view in [4,7]:center=a.face_root.to_global(a.vec(a.meta.eye)-a.rest.Head)-Vector3(.037,0,.061)
        if view==8:center=Vector3(.25,1.04,.40)
        if view in [4,5,7,8]:
            a.position+=focal-center
        if pair:a.position+=axis*span*(i-.5)*.618
        labels[i].visible=a.visible and view<4
        labels[i].position.x=(164+400*i) if pair else 353
        labels[i].text=("M" if i==0 else "F")+"    /    "+LAYERS[layer]+("    LOD 1" if a.far_view else "    LOD 0")
    cam.position=focal+Vector3(sin(angle),.035 if view!=6 else .36,cos(angle))*3.1
    cam.look_at(focal)
    cam.size=span
    cam.h_offset=span*134/648
    active.text="TAB   /   "+["M","F"][who]+"    •    "+VIEWS[view]
    status.text=LAYERS[layer]+"    /    "+("Dual" if pair else "Solo")+"    /    %.2fx"%(1/zoom)
    editor.text="EDIT    "+controls[param]+"    %+.2f"%people[who].val(controls[param])+"\n"+note
    action.text="Sole   %+.1f    %+.1f mm"%[people[who].support[0]*1000,people[who].support[1]*1000]
func command(k):
    if k==KEY_ESCAPE:
        get_tree().quit()
    elif k==KEY_TAB:who=1-who
    elif k==KEY_V:pair=not pair
    elif k>=KEY_F1 and k<=KEY_F9:
        view=8 if k==KEY_F1 else k-KEY_F2
        orbit=0;zoom=1
    elif k==KEY_SPACE:orbit=0;zoom=1
    elif k==KEY_L:
        layer=(layer+1)%4
        for a in people:a.set_layer(layer)
    elif k==KEY_N:
        for a in people:
            a.far_view=not a.far_view
            a.set_layer(layer)
    elif k in [KEY_BRACKETLEFT,KEY_BRACKETRIGHT]:
        param=posmod(param+(1 if k==KEY_BRACKETRIGHT else -1),controls.size())
    elif k in [KEY_EQUAL,KEY_MINUS,KEY_PLUS,KEY_0]:
        var o=people[who].options.duplicate()
        var n=controls[param]
        o[n]=clampf(people[who].val(n)+(.25 if k!=KEY_MINUS else -.25),-1,1)
        people[who].update_body({} if k==KEY_0 else o)
    elif k==KEY_B:blink=.46
    elif k in [KEY_W,KEY_C,KEY_R,KEY_T,KEY_H,KEY_J,KEY_Q]:
        modes[k]=not modes.get(k,false)
    else:extra(k)
func _input(ev):
    if ev is InputEventKey and ev.pressed and not ev.echo:command(ev.keycode)
    if ev is InputEventMouseMotion and ev.button_mask&MOUSE_BUTTON_MASK_RIGHT:orbit-=ev.relative.x*.009
    if ev is InputEventMouseButton and ev.pressed:
        if ev.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=maxf(.42,zoom*.88)
        if ev.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=minf(2.0,zoom/.88)
func _process(dt):
    frame+=1
    t+=dt
    blink=maxf(0,blink-dt)
    for k in [KEY_W,KEY_C,KEY_R,KEY_T,KEY_H,KEY_J,KEY_Q]:
        blend[k]=move_toward(float(blend.get(k,0)),float(modes.get(k,false)),dt*3)
    for a in people:
        a.pose(blend[KEY_W]*sin(t*6),blend[KEY_C],blend[KEY_R],blend[KEY_T],blend[KEY_H],sin(PI*blink/.46),blend[KEY_J],blend[KEY_Q]*sin(t*5)*.63)
    layout()
func init_test():
    if folder.is_empty():return
    for i in 14:
        view=4
        if i in [0,1,2,3]:
            for a in people:a.dress(i,0)
        if i in [4,5,6,7]:
            view=1 if i==5 else 4
            orbit=1.33 if i==4 else (PI if i==6 else 0)
            for a in people:a.dress(2,0 if i<7 else 2)
        if i>=8:
            for a in people:a.dress(0,0)
            view=4 if i<=9 else 0
            if i==8:command(KEY_B)
            if i==9:command(KEY_J)
            if i==10:command(KEY_C)
            if i==11:command(KEY_R)
            if i==12:command(KEY_C);command(KEY_R);command(KEY_W)
            if i==13:command(KEY_W);command(KEY_H);view=5
        for f in (10 if i==8 else 24):await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_jpg(folder.path_join(str(i)+".jpg"),.95)
    get_tree().quit()
func extra(k):pass
