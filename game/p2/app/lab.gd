extends Node3D

const Actor=preload("res://actor.gd")
const BUILD="P2.56c"
const VIEWS=["FRONT","PROFILE","BACK","3/4","FACE","HAND","FEET","EAR","GRIP","CROWN","TORSO"]
const LAYERS=["Surface","Bone","Muscle","Support"]
var people=[]
var gait_test=preload("res://gait_run.gd").new()
var digit_test=preload("res://digit_run.gd").new()
var digit_selection=0
var toe_action=0
var cadence=0
var knee_test=preload("res://knee_run.gd").new()
var patella=preload("res://knee_panel.gd").new()
var bend_hold=-1.
var foot_test=preload("res://foot_run.gd").new()
var plantar=preload("res://foot_panel.gd").new()
var pinch_panel=preload("res://pinch_panel.gd").new()
var fingers=preload("res://digit_panel.gd").new()
var curl_hold=-1.
var motion=preload("res://gait_panel.gd").new()
var stride=preload("res://stride.gd").new()
var bounce=DirectionalLight3D.new()
var grid=Node3D.new()
var cam=Camera3D.new()
var view=0
var who=0
var pair=true
var orbit=0.0
var zoom=1.0
var layer=0
var ui=CanvasLayer.new()
var panel
var markers=preload("res://measure.gd").new()
var measured=false
var arm_view=false
var elbow_view=false
var chart=preload("res://section.gd").new()
var joint=preload("res://joint.gd").new()
var cranial=preload('res://cranial.gd').new()
var hip=preload("res://pelvic_panel.gd").new()
var thigh_test
var thigh=preload("res://thigh_panel.gd").new()
var shoulder=preload("res://shoulder.gd").new()
var room_title
var status
var active
var editor
var action
var frame=0
var t=0.0
var labels=[]
var folder=OS.get_environment("LIVS_P2_CAPTURE")
var capture=OS.get_environment("LIVS_P2_SUITE")
var controls=["Height","HeadHeight","NeckLength","ThoraxLength","TrunkLength","PelvicHeight","UpperArm","Forearm","Femur","Shin","Shoulders","Pelvis","PelvisDepth","Wrist","Ankle","RibDepth","RibWidth","Biceps","Triceps","Flexors","Extensors","Deltoid","Pectoral","Lat","Abdominal","Glute","Quadriceps","NeckWidth","Fat","Distribution","ArmShare","Chest","ChestWidth","ChestHeight","ChestSet","ChestProfile","Waist","Skull","SkullDepth","Jaw","Cheek","Ear","Lid","Brow","Nose","Lip","Hand","PalmDepth","Digits","FingerPad","Thenar","FootWidth","Instep","Toes","ToePad","Heel","Posture","WeightShift","Age","Asymmetry"]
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
    add_child(bounce)
    bounce.rotation_degrees=Vector3(31,-68,0)
    bounce.light_energy=.53
    bounce.light_color=Color("d7e7fa")
    bounce.hide()
    add_child(grid)
    for i in range(-24,25):
        for n in 2:
            var line=block(Vector3(12,.001,.002) if n==0 else Vector3(.002,.001,12),Vector3(0,-.002,i*.25) if n==0 else Vector3(i*.25,-.002,0),"395368" if i%4==0 else "2c4559")
            line.reparent(grid)
    for tag in ["M","F"]:
        var a=Actor.new()
        add_child(a)
        people.append(a)
        a.setup(tag)
    build_panel()
    flex_panel.position=Vector2(891,87)
    flex_panel.size=Vector2(250,410)
    flex_panel.mouse_filter=Control.MOUSE_FILTER_IGNORE
    flex_panel.hide()
    ui.add_child(flex_panel)
    motion.room=self
    motion.position=Vector2(885,84)
    motion.size=Vector2(267,454)
    motion.mouse_filter=Control.MOUSE_FILTER_IGNORE
    motion.hide()
    ui.add_child(motion)
    plantar.room=self
    plantar.position=motion.position
    plantar.size=motion.size
    plantar.mouse_filter=Control.MOUSE_FILTER_IGNORE
    plantar.hide()
    ui.add_child(plantar)
    patella.room=self
    patella.position=motion.position
    patella.size=motion.size
    patella.mouse_filter=Control.MOUSE_FILTER_IGNORE
    patella.hide()
    ui.add_child(patella)
    fingers.room=self
    fingers.position=motion.position
    fingers.size=motion.size
    fingers.mouse_filter=Control.MOUSE_FILTER_IGNORE
    fingers.hide()
    ui.add_child(fingers)
    pinch_panel.room=self
    pinch_panel.position=motion.position
    pinch_panel.size=motion.size
    pinch_panel.mouse_filter=Control.MOUSE_FILTER_IGNORE
    pinch_panel.hide()
    ui.add_child(pinch_panel)
    joint.setup(self)
    markers.room=self
    markers.hide()
    markers.mouse_filter=Control.MOUSE_FILTER_IGNORE
    markers.size=Vector2(884,648)
    markers.clip_contents=true
    ui.add_child(markers)
    chart.people=people
    chart.build_id=BUILD
    chart.hide()
    chart.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ui.add_child(chart)
    shoulder.size=Vector2(884,648)
    shoulder.clip_contents=true
    shoulder.mouse_filter=Control.MOUSE_FILTER_IGNORE
    shoulder.hide()
    ui.add_child(shoulder)
    thigh.lab=self
    thigh.size=Vector2(884,648)
    thigh.clip_contents=true
    thigh.mouse_filter=Control.MOUSE_FILTER_IGNORE
    thigh.hide()
    ui.add_child(thigh)
    hip.lab=self
    hip.size=Vector2(884,648)
    hip.clip_contents=true
    hip.mouse_filter=Control.MOUSE_FILTER_IGNORE
    hip.hide()
    ui.add_child(hip)
    cranial.lab=self
    cranial.size=Vector2(884,648)
    cranial.clip_contents=true
    cranial.mouse_filter=Control.MOUSE_FILTER_IGNORE
    cranial.hide()
    ui.add_child(cranial)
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
    room_title=label(36,18,"L I V S    /    FIGURE ROOM",17)
    box_ui(760,12,98,36,"101e2e")
    label(776,18,BUILD,17,"74e6c6")
    active=label(906,23,"",19,"75ebca")
    status=label(906,59,"",14)
    var y=108
    for line in ["01    CAMERA    D  Torso  F  Arm","F2–5    Front · Side · Back · 3/4","F6–9 Face Hand Feet Ear   O Top","Drag R  Orbit     Wheel  Zoom","Space   Reset       V   Pair / Solo","02    FORM    M Joints    Z Slice","L  Layer   N  LOD   A  Growth","[  ]   Parameter       −  +   Edit","0 Reset   Y Hair   U Alpha   P Style","03    MOTION    S  Shoulder","W   Walk      C   Squat     R   Raise","T   Twist      H   Curl       Q   Turn","B   Blink      J   Jaw        G   Grasp","K Carry   I Slip   F1 Grip   X Limb","04    PROFILE       Home  Skull","F10   Save    F11   Load    Esc   Exit"]:
        var heading=line.begins_with("0") and line[1]!=" "
        if heading:
            box_ui(906,y-5,222,1,"345062")
            y+=3
        label(906,y,line,14 if not heading else 13,"76dfc5" if heading else "d3e0ea")
        y+=25
    label(906,519,"1Hand 2Foot 3Gait 4Curl 5Sole 6Thigh 7Knee 9Hip",10,"75ebca")
    editor=label(906,542,"",15,"ffca83")
    action=label(906,619,"",14)
    for i in 2:labels.append(label(100+i*420,605,"",14,"b2cedb"))
func layout():
    markers.visible=measured and ((view<4 and not grasp) or (arm_view and view==8)) and not chart.visible and not adult
    if markers.visible:markers.queue_redraw()
    room_title.visible=view!=10 and not (grasp and view==8)
    var angle=[0.0,PI*.5,PI,PI*.25,.08,1.42,.05,1.24,-.39,.23,0.][view]+orbit
    var span=[2.32,2.32,2.32,2.32,.62,.48,.66,.5,.53,.61,1.54][view]*zoom
    # Give both silhouettes room at oblique and side bearings. Independent
    # of head shape, hair, transparency and resolution. Preserve frontal scale.
    if pair and view==4:
        span=maxf(span,minf(zoom/.86,1.)*lerpf(.622,.804,smoothstep(.21,.94,absf(sin(angle)))))
    if pair and view<4:span*=1+.42*blend[KEY_R]
    # Use the same floor and crown margins as the resting object view.
    var dropping=grasp in [3,4]
    if view==8 and (dropping or not grasp):span=2.44*zoom
    var focus=[.91,.91,.91,.91,1.60,.9,.117,1.6,1.04,1.6,1.154][view]
    var focal=Vector3(0,focus,0)
    if view==8 and grasp:
        if not dropping:
            angle=-1.37+orbit
            focal=Vector3(.255,1.12,.355)
        if pinch_panel.visible:
            var inspecting=people[who]
            var hand=inspecting.to_global(inspecting.pivot("HandL").origin)
            var base=inspecting.to_global(inspecting.pivot("Digit2L").origin)
            var center=base.lerp(hand,.3)
            focal=center.lerp(piece.position,.40)
            span=(.32+.9*maxf(0.,center.distance_to(piece.position)-.13))*zoom
            angle=[-.46,1.16,-1.72][pinch_panel.view_index]+orbit
        if arm_view:
            angle=1.02+orbit
            span=1.02*zoom
            focal=Vector3(.286,1.18,.208)
            if elbow_view:
                var actor=people[who]
                angle=.99+orbit
                span=.33*zoom
                focal=actor.to_global(actor.pivot("ForeL").origin)
    elif view<4 or view==10 or view==6:focal.z=walk_time
    bounce.visible=plantar.visible
    grid.visible=not plantar.visible and not patella.visible and not hip.visible
    if cranial.visible:
        angle=cranial.angle()
        span=(.180 if cranial.detail else .504)*zoom
        if not cranial.detail:span*=1.+.13*abs(sin(angle))
    if hip.visible:
        angle=[.09,-1.10,1.45][hip.angle_id]*(1. if hip.side=="L" else -1.)+orbit
        span=(.68 if hip.skin else .972)*zoom
        focal=Vector3(0,.83,0)
    if patella.visible:
        angle=[PI*.5,.85,0.][patella.angle_id]+orbit
        span=.54*zoom
        focal=Vector3(0,.52,0)
        patella.measure()
    if plantar.visible:
        angle=[-1.28,.29,1.16][plantar.angle_id]+orbit
        span=[.46,.39,.46][plantar.angle_id]*zoom
        focal=Vector3(0,.079,0)
        plantar.queue_redraw()
    grid.position.z=roundf(focal.z)
    var axis=Vector3(cos(angle),0,-sin(angle))
    for i in 2:
        var a=people[i]
        a.visible=pair or i==who
        var isolate=fingers.visible or (pinch_panel.visible and i==who)
        if not isolate:a.hand_detail(false)
        a.leg_detail("skin" if hip.visible and hip.skin else "hip"+hip.side if hip.visible else "knee"+patella.side if patella.visible else "sole" if plantar.visible else "")
        if isolate:a.hand_detail(true)
        a.position.x=0;a.position.z=.08 if grasp else walk_time
        var center=Vector3.ZERO
        if view==6:a.position.z=walk_time-.048
        if view==5:
            center=a.to_global(a.pivot("HandL").origin)+Vector3(0,-.106,0)
            if fingers.visible:center+=Vector3(-.030,0,.018)
        if view in [4,7,9]:center=a.face_root.to_global(a.vec(a.meta.eye)-a.standard.Head)-Vector3(.037,0,.061)
        if cranial.visible:
            if cranial.detail:center=cranial.center(a)
            else:center.y-=.026
        if view==8:center=Vector3(.25,1.04,.40)
        if view in [4,5,7,9]:
            a.position+=focal-center
        if plantar.visible:
            var ankle=a.to_global(a.pivot("FootL").origin)
            var shift=Vector3(-ankle.x-.018,0,-ankle.z-.064)
            a.position+=shift
            plantar.origin[i]=shift
        if hip.visible:
            var head=a.pivot("Thigh"+hip.side).origin
            var focus_point=head.lerp(a.pivot("Shin"+hip.side).origin,.37)
            if hip.skin:
                focus_point=head.lerp(a.pivot("Shin"+hip.side).origin,.065)
                focus_point.x=0.
            else:focus_point.x*=.50
            a.position+=focal-a.to_global(focus_point)
        if patella.visible:a.position+=focal-a.to_global(a.pivot("Shin"+patella.side).origin)
        if pair:a.position+=axis*span*(i-.5)*(.66 if view==4 else .618)
        labels[i].visible=not hip.visible and a.visible and (view<4 or plantar.visible or patella.visible) and not markers.visible
        labels[i].position.x=(164+400*i) if pair else 353
        labels[i].text=("M" if i==0 else ("Growth" if adult else "F"))+"    /    "+("Extensor" if layer==2 and patella.visible else LAYERS[layer])+("    LOD 1" if a.far_view else "    LOD 0")
    cam.position=focal+Vector3(sin(angle),.035 if view!=6 else .36,cos(angle))*3.1
    if view==9:cam.position=focal+Vector3(sin(angle)*.22,1.,cos(angle)*.22)*3.1
    if plantar.visible:
        var pitch=[.09,-1.52,.81][plantar.angle_id]
        cam.position=focal+Vector3(sin(angle)*cos(pitch),sin(pitch),cos(angle)*cos(pitch))*3.1
    if patella.visible:cam.position.y=focal.y
    cam.look_at(focal)
    cam.size=span
    cam.h_offset=span*134/648
    piece.visible=grasp!=0 or view==8
    active.text="TAB   /   "+["M","F"][who]+"    •    "+VIEWS[view]
    status.text=LAYERS[layer]+"    /    "+("Dual" if pair else "Solo")+"    /    %.2fx"%(1/zoom)
    editor.text="EDIT    "+controls[param]+"    %+.2f"%people[who].val(controls[param])+"\n"+note
    if cranial.visible:
        active.text="TAB   /   "+people[who].sex+"    •    SKULL"
        status.text="M   Focus     T   Angle     L   Skin"
        action.text="Q  Turn     J  Jaw     Home  Exit"
        cranial.measure()
        return
    if hip.visible:
        active.text="TAB   /   "+people[who].sex+"    •    HIP"
        status.text="M   Area map     N   LOD" if hip.skin else "L   Skin     T   Angle"
        note="L   Attachments     T   Angle" if hip.skin else "8   Side      T   Angle"
        action.text="C   Squat      W   Walk      9   Exit"
        hip.measure()
        return
    if thigh.visible:
        active.text="TAB   /   "+people[who].sex+"    •    THIGH"
        status.text="Rest    /    LOD "+str(int(people[who].far_view))
        action.text="8   Side     6   Exit"
        return
    if chart.visible:status.text="Arm sections    /    F  Exit" if chart.arm_mode else "Rest sections  /  M + F"
    if arm_view and view==8:
        active.text="ARM   /   "+people[who].sex+"    •    LOD "+str(int(people[who].far_view))
        status.text="M  Joints     D  Elbow     E  Grip"
    if grasp and view==8:
        var mode="CORRECTED" if people[who].corrective else "BASE"
        if elbow_view:
            active.text="ELBOW   /   "+people[who].sex+"    •    LOD "+str(int(people[who].far_view))
            status.text="D  Arm     E  Grip     Drag  Orbit"
        action.text="4  Flexor     Z  "+mode+"     F  Bones"
        if not arm_view:
            status.text="9   Pinch     E   Arm     Drag   Orbit"
        if pinch_panel.visible:
            active.text="HAND   /   "+people[who].sex+"    •    LOD "+str(int(people[who].far_view))
            status.text=("Bones" if layer==1 else "Skin")+"     /     Drag to orbit"
            action.text="G   Release       9   Return"
            pinch_panel.queue_redraw()
        if belly_view:
            var person=people[who]
            flex_panel.show()
            flex_panel.collect(person)
            var upper=person.pivot("ArmL")
            var root_point=person.to_global(upper.origin)
            var end=person.to_global(person.pivot("ForeL").origin)
            var down=(end-root_point).normalized()
            var side=(upper.basis*(Vector3.BACK.cross(person.rest.ForeL-person.rest.ArmL)).normalized()).rotated(down,orbit+.06)
            var target=root_point.lerp(end,.51)
            cam.position=target+side*2.
            cam.look_at(target,-down)
            cam.size=.42*zoom
            cam.h_offset=cam.size*134/648
            active.text="FLEXOR    /    "+person.sex+"   LOD "+str(int(person.far_view))
            status.text="L  "+LAYERS[layer]+"    M  "+("Active" if person.belly.enabled else "Control")
            action.text="Elbow  %.1f°     Drive  %.2f    4  Exit"%[rad_to_deg(person.belly.angle),person.belly.factor]
        if joint.enabled:joint.layout(self)
        return
    if patella.visible:
        active.text="KNEE    /    "+people[who].sex+"    •    LOD "+str(int(people[who].far_view))
        status.text=["Skin","Bone","Extensor"][layer]+"    /    %.2fx"%(1/zoom)
        action.text="C   Squat      ,   .   Step     7   Exit"
        return
    if view==6 and people[who].measure_feet:
        var h=people[who].region_height
        action.text="L   Heel %.1f    Ball %.1f mm"%[h[2]*1000,h[3]*1000]
        return
    action.text="Sole   %+.1f    %+.1f mm"%[people[who].support[0]*1000,people[who].support[1]*1000]
    if view in [4,9] and not adult:
        action.text="8  Hair sheen   "+("OFF" if hair_matte else "ON")

var belly_view=false
var flex_panel=preload("res://flex_section.gd").new()
func close_belly():
    if not belly_view:return
    belly_view=false
    flex_panel.hide()
    layer=0
    people[who].belly.enabled=true
    people[who].set_layer(0)
func command(k):
    if grasp and k==KEY_4 and not people[who].special and not pinch_panel.visible:
        if belly_view:
            close_belly()
        else:
            joint.close(self)
            arm_view=true
            measured=false
            elbow_view=false
            view=8
            zoom=1.
            orbit=0.
            flex_panel.proximal=true
            belly_view=true
        return
    if belly_view:
        if k==KEY_3:
            flex_panel.proximal=not flex_panel.proximal
            return
        if k==KEY_L:
            layer=(layer+1)%4
            people[who].set_layer(layer)
            return
        if k==KEY_M:
            people[who].belly.enabled=not people[who].belly.enabled
            return
        if k in [KEY_E,KEY_D,KEY_F,KEY_F5,KEY_F11,KEY_9]:close_belly()
    if cranial.visible:
        if k==KEY_HOME:
            cranial.close()
            return
        if k==KEY_M:
            cranial.detail=not cranial.detail
            cranial.axis=0
            orbit=0.
            zoom=1.
            cranial.set_surface(false)
            return
        if k==KEY_T:
            cranial.axis=(cranial.axis+1)%4
            orbit=0.
            return
        if k==KEY_L:
            cranial.set_surface(layer!=0)
            if layer==0:cranial.detail=false
            return
        if k==KEY_N:
            for a in people:a.far_view=not a.far_view
            cranial.set_surface(layer==0)
            return
        if k not in [KEY_ESCAPE,KEY_SPACE,KEY_TAB,KEY_Q,KEY_J,KEY_B,KEY_C,KEY_R,KEY_BRACKETLEFT,KEY_BRACKETRIGHT,KEY_EQUAL,KEY_PLUS,KEY_MINUS,KEY_0]:return
    elif k==KEY_HOME:
        if adult or grasp or hip.visible or patella.visible or thigh.visible or shoulder.visible or plantar.visible or fingers.visible or chart.visible or motion.visible or joint.enabled:return
        for a in people:
            if not a.meta.has("cranium"):return
        cranial.open()
        return
    if hip.visible:
        if k==KEY_L:
            hip.skin=not hip.skin
            if not hip.skin:hip.clear_surface()
            layer=0 if hip.skin else 2
            for a in people:a.set_layer(layer)
            zoom=1.;orbit=0.
            return
        if hip.skin and k==KEY_M:
            hip.paint=not hip.paint
            return
        if k==KEY_N:
            for a in people:
                a.far_view=not a.far_view
                a.set_layer(layer)
            return
        if k==KEY_8:
            hip.side="R" if hip.side=="L" else "L"
            return
        if k==KEY_T:
            hip.angle_id=(hip.angle_id+1)%3
            orbit=0.;zoom=1.
            return
        if k in [KEY_COMMA,KEY_PERIOD]:
            bend_hold=clampf(blend.get(KEY_C,0.)+(.1 if k==KEY_PERIOD else -.1),0.,1.)
            modes[KEY_C]=bend_hold>.5
            return
        if k==KEY_C:bend_hold=-1.
        if k not in [KEY_W,KEY_C,KEY_SPACE,KEY_TAB,KEY_BRACKETLEFT,KEY_BRACKETRIGHT,KEY_EQUAL,KEY_PLUS,KEY_MINUS,KEY_0]:
            hip.clear_surface()
            hip.hide()
            wardrobe()
            layer=0;view=0;orbit=0.;zoom=1.;bend_hold=-1.
            for a in people:a.set_layer(0)
            note="Controls"
            if k==KEY_9:return
    if k==KEY_9 and not grasp and not adult and not people[0].special and not people[1].special:
        neutral()
        motion.hide()
        chart.hide()
        layer=2;view=0;pair=true;zoom=1.;orbit=0.
        for a in people:a.set_layer(2)
        param=controls.find("Pelvis")
        hip.angle_id=0
        hip.side="L"
        hip.show()
        note="8   Side      T   Angle"
        return
    if thigh.visible:
        if k in [KEY_8,KEY_LEFT,KEY_RIGHT]:
            if k==KEY_8:thigh.side="R" if thigh.side=="L" else "L"
            else:thigh.level=posmod(thigh.level+(1 if k==KEY_RIGHT else -1),thigh.LEVELS.size())
            thigh.queue_redraw()
            return
        if k in [KEY_N,KEY_TAB,KEY_BRACKETLEFT,KEY_BRACKETRIGHT,KEY_EQUAL,KEY_PLUS,KEY_MINUS,KEY_0]:
            thigh.queue_redraw()
        else:
            thigh.hide()
            note="Controls"
            if k==KEY_6:return
    if k==KEY_6 and not plantar.visible and not patella.visible and not grasp and not adult and not people[0].special and not people[1].special:
        neutral()
        motion.hide()
        chart.hide()
        view=0;pair=true;zoom=1.;orbit=0.
        param=controls.find("Quadriceps")
        thigh.level=2
        thigh.side="L"
        note="Left / Right   Slice"
        thigh.show()
        thigh.queue_redraw()
        return
    if k==KEY_8 and view in [4,9] and not adult and not grasp and not patella.visible:
        hair_matte=not hair_matte
        wardrobe()
        return
    if pinch_panel.handle(k):return
    if patella.visible:
        if k==KEY_8:
            patella.side="R" if patella.side=="L" else "L"
            return
        if k in [KEY_COMMA,KEY_PERIOD]:
            bend_hold=clampf(blend.get(KEY_C,0.)+(.1 if k==KEY_PERIOD else -.1),0.,1.)
            modes[KEY_C]=bend_hold>.5
            return
        if k==KEY_C:bend_hold=-1.
        if k==KEY_L:
            layer=(layer+1)%3
            for a in people:a.set_layer(layer)
            return
        if k==KEY_T:
            patella.angle_id=(patella.angle_id+1)%3
            zoom=1.;orbit=0.
            return
        if k in [KEY_1,KEY_2,KEY_3,KEY_4,KEY_5,KEY_7,KEY_A,KEY_G,KEY_Z,KEY_D,KEY_O,KEY_F,KEY_M,KEY_X,KEY_S,KEY_F11] or (k>=KEY_F1 and k<=KEY_F9):
            patella.hide()
            bend_hold=-1.;cadence=0
            layer=0;view=0;orbit=0.;zoom=1.
            for a in people:a.set_layer(0)
            note="Controls"
            if k==KEY_7:return
    if (plantar.visible or patella.visible) and k==KEY_6:
        cadence=(cadence+1)%3
        return
    if plantar.visible and k in [KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN]:
        if stride.state!=stride.IDLE or modes.get(KEY_W,false):return
        if k==KEY_UP:toe_action=0 if toe_action==1 else 1
        if k==KEY_DOWN:toe_action=0 if toe_action==2 else 2
        if k in [KEY_LEFT,KEY_RIGHT]:
            digit_selection=posmod(digit_selection+(1 if k==KEY_RIGHT else -1),6)
        return
    if k==KEY_W:
        toe_action=0
        if cadence==2:cadence=0
    if plantar.visible and k==KEY_T:
        plantar.angle_id=(plantar.angle_id+1)%3
        zoom=1.;orbit=0.
        return
    if plantar.visible and (k in [KEY_1,KEY_2,KEY_3,KEY_4,KEY_5,KEY_7,KEY_A,KEY_G,KEY_Z,KEY_D,KEY_O,KEY_F,KEY_M,KEY_X,KEY_S,KEY_F11] or (k>=KEY_F1 and k<=KEY_F9)):
        plantar.hide()
        clear_toes()
        layer=0
        for a in people:a.set_layer(0)
        note="Controls"
        if k==KEY_5:return
    if k in [KEY_5,KEY_7] and not adult and not grasp:
        if people[0].special or people[1].special:
            note="X   /   Return to base"
            return
        fingers.hide()
        curl_hold=-1.
        motion.hide()
        chart.hide()
        shoulder.hide()
        measured=false
        view=6;orbit=0.;zoom=1.
        layer=0
        for a in people:a.set_layer(0)
        if k==KEY_7:
            param=controls.find("Femur")
            note="Drag to orbit   /   Space reset"
            patella.side="L"
            patella.angle_id=0
            patella.show()
            return
        param=controls.find("FootWidth")
        note="Left foot   /   skin distances"
        plantar.angle_id=0
        plantar.show()
        return
    if k==KEY_4 and not adult and not grasp:
        fingers.visible=not fingers.visible
        motion.hide()
        chart.hide()
        shoulder.hide()
        measured=false
        if fingers.visible:
            view=5;orbit=-2.51;zoom=.84
            layer=0
            for a in people:a.set_layer(0)
            param=controls.find("Digits")
            note="H   /   Curl"
        else:
            curl_hold=-1.
            layer=0
            for a in people:a.set_layer(0)
            note="Controls"
        return
    if fingers.visible:
        if k in [KEY_COMMA,KEY_PERIOD]:
            curl_hold=clampf(blend.get(KEY_H,0.)+(.1 if k==KEY_PERIOD else -.1),0.,1.)
            modes[KEY_H]=curl_hold>.5
            return
        if k==KEY_L and not (people[0].special or people[1].special):
            layer=1 if layer==0 else 0
            for a in people:a.set_layer(layer)
            return
        if k==KEY_H:curl_hold=-1.
        if k in [KEY_S,KEY_F,KEY_Z,KEY_A,KEY_G,KEY_1,KEY_2,KEY_3,KEY_M,KEY_D,KEY_O,KEY_X,KEY_F11] or (k>=KEY_F1 and k<=KEY_F9):
            fingers.hide()
            layer=0
            for a in people:a.set_layer(0)
            curl_hold=-1.
    if k==KEY_3 and not adult and not grasp:
        motion.visible=not motion.visible
        if motion.visible:
            motion.history.clear()
            chart.hide()
            shoulder.hide()
            measured=false
            view=1;orbit=0.;zoom=1.
            param=controls.find("WeightShift")
            note="Lateral bias    /    [ ] edit"
        else:note="Controls"
        return
    if k in [KEY_S,KEY_F,KEY_Z,KEY_A,KEY_G,KEY_1,KEY_2,KEY_F1,KEY_F6,KEY_F7,KEY_F9,KEY_D,KEY_O,KEY_X,KEY_F11]:
        motion.hide()
    if k==KEY_S and not adult and not people[0].special and not people[1].special:
        if shoulder.visible:shoulder.hide()
        else:
            joint.close(self)
            shoulder.start(self)
        return
    if shoulder.visible:
        if k==KEY_M:
            shoulder.edges=not shoulder.edges
            return
        if k in [KEY_1,KEY_2,KEY_F1,KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_F6,KEY_F7,KEY_F8,KEY_F9,KEY_F,KEY_Z,KEY_A,KEY_D,KEY_X,KEY_G,KEY_E,KEY_F11,KEY_O]:shoulder.hide()
        if k in [KEY_TAB,KEY_N]:shoulder.series.clear()
    if joint.enabled and k==KEY_L:
        joint.tissue(self)
        return
    if grasp and k==KEY_F:
        if joint.enabled:joint.close(self)
        else:joint.open(self)
        return
    if joint.enabled and k in [KEY_G,KEY_E,KEY_M,KEY_N,KEY_F5,KEY_D,KEY_F11]:joint.close(self)
    if k in [KEY_Z,KEY_F] and not adult and not grasp and not people[0].special and not people[1].special:
        chart.visible=not chart.visible or chart.arm_mode!=(k==KEY_F)
        chart.arm_mode=k==KEY_F
        chart.queue_redraw()
        return
    if chart.visible:
        if k in [KEY_N,KEY_TAB,KEY_BRACKETLEFT,KEY_BRACKETRIGHT,KEY_EQUAL,KEY_PLUS,KEY_MINUS,KEY_0]:chart.queue_redraw()
        else:chart.hide()
    if grasp and k==KEY_Z:
        people[who].corrective=not people[who].corrective
        return
    if grasp and k==KEY_D:
        view=8
        arm_view=true
        measured=false
        elbow_view=not elbow_view
        zoom=1.
        orbit=0.
        return
    if grasp and (k==KEY_E or k==KEY_M):
        elbow_view=false
        view=8
        if k==KEY_E:
            arm_view=not arm_view
            measured=false
            zoom=1.
            orbit=0.
        else:
            arm_view=true
            measured=not measured
        return
    if k==KEY_M and not adult and not grasp:
        measured=not measured
        if measured and view>=4:view=0;zoom=1.;orbit=0.
        return
    if k==KEY_ESCAPE:
        emit({"event":"escape","n":rig_frame})
        get_tree().quit()
    elif adult and k not in [KEY_A,KEY_N,KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_W,KEY_C,KEY_R,KEY_SPACE]:return
    elif grasp>0 and k not in [KEY_G,KEY_K,KEY_F5,KEY_F10,KEY_F11,KEY_B,KEY_J,KEY_N,KEY_SPACE,KEY_F12]:return
    elif k==KEY_TAB:who=1-who
    elif k==KEY_V:pair=not pair
    elif k in [KEY_1,KEY_2]:
        var hands=k==KEY_1
        view=5 if hands else 6
        param=controls.find("Hand" if hands else "FootWidth")
        orbit=0. if hands else 1.43
        zoom=.86 if hands else 1.06
        note="Rest   /   [ ] select" if hands else "Heel + ball    /    left foot"

    elif k>=KEY_F1 and k<=KEY_F9:
        if grasp:
            elbow_view=false
            measured=false
            arm_view=false
        view=8 if k==KEY_F1 else k-KEY_F2
        orbit=0;zoom=1
    elif k==KEY_D:view=10;orbit=0;zoom=1
    elif k==KEY_O:view=9;orbit=0;zoom=1
    elif k==KEY_SPACE:orbit=0;zoom=1
    elif k==KEY_L:
        if people[0].special or people[1].special:
            note="X   /   Return to base"
            return
        layer=(layer+1)%4
        for a in people:a.set_layer(layer)
    elif k==KEY_N:
        for a in people:
            a.far_view=not a.far_view
            a.set_layer(layer)
        if not adult:wardrobe()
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
    if ev is InputEventKey and ev.pressed and not ev.echo:
        if suite:inputs.append(OS.get_keycode_string(ev.keycode))
        command(ev.keycode)
    if ev is InputEventMouseMotion and ev.button_mask&MOUSE_BUTTON_MASK_RIGHT:orbit-=ev.relative.x*.009
    if ev is InputEventMouseButton and ev.pressed and not adult:
        if ev.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=maxf(.42,zoom*.88)
        if ev.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=minf(2.0,zoom/.88)
func _process(dt):
    if measurement:return
    if armed:dt=1./30.
    for a in people:a.speed=dt
    if armed and capture!="bench":t=rig_frame/30.
    if armed and capture in ["groom","thorax","drape"]:t=(rig_frame-head_clock-1.)/30.
    frame+=1
    t+=dt
    blink=maxf(0,blink-dt)
    for k in [KEY_W,KEY_C,KEY_R,KEY_T,KEY_H,KEY_J,KEY_Q]:
        blend[k]=move_toward(float(blend.get(k,0)),float(modes.get(k,false)),dt*(2. if k==KEY_H else 3.))
    if bend_hold>=0.:blend[KEY_C]=bend_hold
    if curl_hold>=0.:blend[KEY_H]=curl_hold
    if cadence!=2:stride.tick(dt*(.25 if cadence==1 else 1.),modes.get(KEY_W,false),adult!=null)
    walk_time=stride.travel
    for a in people:
        if grasp and a==people[who]:continue
        if not pair and a!=people[who] and not a.support.is_empty():continue
        a.measure_feet=view==6 or motion.visible or capture in ["extremities","gait","digits","foot"]
        if plantar.visible:
            a.toes.active=digit_selection
            a.toes.lift=move_toward(a.toes.lift,1. if toe_action==1 else 0.,dt*4.)
            a.toes.curl=move_toward(a.toes.curl,1. if toe_action==2 else 0.,dt*4.)
        var walking=stride.state!=stride.IDLE or a.val("WeightShift")!=0. or blend[KEY_C]>0.
        a.pose(stride.signal_arm,blend[KEY_C],blend[KEY_R],blend[KEY_T],blend[KEY_H],sin(PI*blink/.46),blend[KEY_J],blend[KEY_Q]*sin(t*5)*.63,null,0.,0.,stride if walking else null)
    if grasp:
        grip_step(dt)
        people[who].facial_pose(sin(PI*blink/.46),blend[KEY_J])
    layout()
    motion.take()
    if fingers.visible:fingers.queue_redraw()
    if shoulder.visible:shoulder.layout()
    if folder!="" and not announced:
        announced=true
        emit({"event":"draw","build":BUILD,"config":config(),"pid":OS.get_process_id()})
var announced=false
var growth
var adult
func toggle_growth():
    neutral()
    view=0;orbit=0;zoom=1;pair=true;who=0
    if adult:
        growth.hide()
        people[1]=adult
        adult=null
        note="Adult comparison"
    else:
        if not growth:
            growth=Actor.new()
            add_child(growth)
            growth.setup("Growth")
        adult=people[1]
        adult.hide()
        people[1]=growth
        growth.far_view=people[0].far_view
        growth.set_layer(0)
        note="Growth   /   A to return"
var hair_matte=false
var alpha=3
var piece
var home=Vector3(.255,1.07,.355)
var half=Vector3(.016,.018,.0425)
var grasp=0
var grab_t=0.0
var hold_t=0.0
var carry=false
var anchor=Vector3.ZERO
var contacts=[]
var last_depth=0.0
var walk_time=0.0
var profile="user://p2-person.json"
var suite
var measurement=false
var inputs=[]
var armed=false
func wardrobe():
    for i in 2:people[i].dress(hair_id[i],alpha,hair_matte)
    note=["Bare","Crop","Long","Curl"][hair_id[who]]+"  /  "+["Cutout","Dither","Blend","Fringe"][alpha]
func swap_limb(i):
    var old=people[i]
    var a=Actor.new()
    add_child(a)
    a.setup(["M","F"][i]+("" if old.special else "X"))
    a.far_view=old.far_view
    a.update_body(old.options)
    people[i]=a
    old.queue_free()
    a.dress(hair_id[i],alpha,hair_matte)
    note="Right forearm" if a.special else "Base limb"
func config():
    return {"schema":3,"special":[people[0].special,people[1].special],"models":[people[0].options,people[1].options],"hair":hair_id,"alpha":alpha,"view":view,"orbit":orbit,"zoom":zoom,"selected":who,"pair":pair}
func numeric(x,l,h):return typeof(x) in [TYPE_FLOAT,TYPE_INT] and is_finite(x) and x>=l and x<=h
func valid(x):
    if typeof(x)!=TYPE_DICTIONARY or x.size()!=10:return false
    for field in config():
        if not x.has(field):return false
    for f in ["view","alpha","selected","schema"]:
        if not numeric(x[f],0,{"view":10,"alpha":3,"selected":1,"schema":3}[f]) or int(x[f])!=x[f]:return false
    if int(x.schema) not in [2,3] or typeof(x.pair)!=TYPE_BOOL or not numeric(x.zoom,.42,2.0) or not numeric(x.orbit,-10000,10000):return false
    for f in ["models","hair","special"]:
        if typeof(x[f])!=TYPE_ARRAY or x[f].size()!=2:return false
    for i in 2:
        if typeof(x.special[i])!=TYPE_BOOL:return false
        if not numeric(x.hair[i],0,3) or int(x.hair[i])!=x.hair[i]:return false
        if typeof(x.models[i])!=TYPE_DICTIONARY:return false
        for k in x.models[i]:
            if k not in controls or not numeric(x.models[i][k],-1,1):return false
    return true
func save_profile(x):
    if not valid(x):return false
    var f=FileAccess.open(profile+".next",FileAccess.WRITE)
    if not f:return false
    f.store_string(JSON.stringify(x,"",true,true))
    f.close()
    if DirAccess.rename_absolute(profile+".next",profile)!=OK:return false
    return true
func clear_toes():
    cadence=0
    digit_selection=0
    toe_action=0
    for a in people:
        a.toes.lift=0.;a.toes.curl=0.;a.toes.active=0

func neutral():
    close_belly()
    if cranial.visible:cranial.close()
    hip.clear_surface()
    hip.hide()
    thigh.hide()
    hair_matte=false
    pinch_panel.stop()
    clear_toes()
    bend_hold=-1.
    patella.hide()
    plantar.hide()
    fingers.hide()
    curl_hold=-1.
    shoulder.hide()
    joint.close(self)
    elbow_view=false
    arm_view=false
    measured=false
    modes.clear()
    for a in people:
        a.corrective=true
        if a.planar:
            a.planar=false
            a.update_body(a.options)
    wardrobe()
    blend.clear()
    blink=0
    walk_time=0
    stride.reset()
    layer=0
    grasp=0;carry=false;grab_t=0;hold_t=0
    piece.position=home
    contacts=[]
    last_depth=0
    for a in people:a.set_layer(0)
func restore():
    if not FileAccess.file_exists(profile):return false
    var p=JSON.new()
    if p.parse(FileAccess.get_file_as_string(profile))!=OK or not valid(p.data):return false
    var x=p.data
    if x.schema==2:
        for model in x.models:
            if model.has("Skull"):model.SkullDepth=model.Skull
    neutral()
    for i in 2:
        if x.special[i]!=people[i].special:swap_limb(i)
        people[i].update_body(x.models[i])
        hair_id[i]=int(x.hair[i])
    alpha=int(x.alpha)
    who=int(x.selected)
    view=int(x.view)
    pair=x.pair
    orbit=x.orbit;zoom=x.zoom
    wardrobe()
    return true
func extra(k):
    match k:
        KEY_A:toggle_growth()
        KEY_P:
            for a in people:
                a.planar=not a.planar
                a.update_body(a.options)
            wardrobe()
            note="Block study" if people[0].planar else "Flow study"
        KEY_X:
            neutral()
            swap_limb(who)
        KEY_Y:
            hair_id[who]=(hair_id[who]+1)%4
            wardrobe()
        KEY_U:
            alpha=(alpha+1)%4
            wardrobe()
        KEY_F10:note="Saved" if save_profile(config()) else "Save rejected"
        KEY_F11:note="Restored" if restore() else "Load rejected"
        KEY_I:
            slippery=not slippery
            note="Low friction" if slippery else "Normal friction"
        KEY_G:
            if grasp==0:
                neutral()
                pair=false;view=8;orbit=0;zoom=1;grasp=1
            elif grasp==2:
                if view==8 and not arm_view:zoom=1.
                grasp=3
                anchor=piece.position
            else:neutral()
        KEY_K:
            if grasp==2:carry=true
        KEY_F12:
            if folder!="" and not armed:
                armed=true
                run_suite()
func init_test():
    piece=block(half*2,home,"f9a342")
    if folder!="":
        profile=folder.get_base_dir().path_join("p2-person.json")
        suite=FileAccess.open(folder.path_join("run.jsonl"),FileAccess.WRITE)
        emit({"event":"boot","path":OS.get_executable_path(),"pid":OS.get_process_id(),"build":BUILD,"gpu":RenderingServer.get_video_adapter_name()})
    if restore():note="Restored"
func emit(row):
    if suite:
        suite.store_line(JSON.stringify(row,"",true,true))
        suite.flush()
var slippery=false
const WEIGHT_N=.04*9.81
var carried=Vector3.ZERO
func grip_step(dt):
    var a=people[who]
    a.position.x=0
    a.position.z=.08
    if grasp==1:
        grab_t=move_toward(grab_t,1,dt*1.24)
    if grasp==2 and carry:hold_t=minf(1,hold_t+dt*1.35)
    if grasp==3:grab_t=move_toward(grab_t,0,dt*1.24)
    var delta=Vector3(-.062,.095,.042)*smoothstep(0.,1.,hold_t)
    var target=home+delta
    a.move_hand(target,grab_t)
    if grasp==2:
        piece.position=a.to_global(a.pivot("HandL").origin)+carried
    if grasp==3:
        piece.position=anchor
        piece.position.y=maxf(half.y,anchor.y-3.2*pow(maxf(0,.69-grab_t),2))
        if grab_t<=0:grasp=4
    contacts=a.contacts(piece.position,half)
    var gaps=contacts[0]
    var mu=.015 if slippery else .45
    var capacity=a.friction_capacity(mu)
    var ok=not a.cannot_reach and a.opposition_ok and capacity>=WEIGHT_N
    if grasp==1 and grab_t>=1:
        if ok:
            grasp=2
            carried=piece.position-a.to_global(a.pivot("HandL").origin)
        else:grasp=5
    if grasp==2 and not ok:
        grasp=5
    note=["Idle","Approach","Hold","Release","Free","No contact"][grasp]
    if grasp==5 and a.opposition_ok:note="Slip"
    if grasp==5 and a.cannot_reach:note="Out of reach"
    if grasp==2 or grasp==5:
        note+="   %.1f / %.1f mm²\nLimit  %.3f N   /   %.3f N"%[a.patch[0],a.patch[1],capacity,WEIGHT_N]
func tap(k):
    for down in [true,false]:
        var e=InputEventKey.new()
        e.keycode=k
        e.pressed=down
        Input.parse_input_event(e)
        Input.flush_buffered_events()
func drag():
    var e=InputEventMouseMotion.new()
    e.relative=Vector2(-38,0)
    e.button_mask=MOUSE_BUTTON_MASK_RIGHT
    Input.parse_input_event(e)
    for d in [true,false]:
        var b=InputEventMouseButton.new()
        b.button_index=MOUSE_BUTTON_WHEEL_UP
        b.pressed=d
        Input.parse_input_event(b)
    Input.flush_buffered_events()
func triple(q):return [q.x,q.y,q.z]
var distal=preload("res://extremities.gd").new()
func record(stage,n):
    for i in n:
        await RenderingServer.frame_pre_draw
        var models=[]
        for a in people:
            var hand=a.to_global(a.pivot("HandL").origin)
            var shoulder=a.to_global(a.pivot("ArmL").origin)
            var femur=a.to_global(a.pivot("ThighL").origin)
            var delta=0.
            if not a.options.is_empty():
                var base=a.library[a.sex][int(a.far_view)+1][0][0]
                for j in range(0,base.size(),11):
                    delta=maxf(delta,a.orig[int(a.far_view)][j].distance_to(base[j]))
            models.append({"sole":a.support,"wrist":triple(hand),"arm":triple(shoulder),"hip":triple(femur),"pos":triple(a.position),"shape_delta":delta,"lod":int(a.far_view),"head":triple(a.pivot("Head").basis.z),"visible":a.visible,"sex":a.sex,"swing":a.swing,"bones":a.rig.get_bone_count()})
        var event={"event":"frame","n":rig_frame,"stage":stage,"keys":inputs.duplicate(),"config":config(),"models":models,"layer":layer,"grip":grasp,"piece":triple(piece.position),"contact":contacts.slice(0,2),"blink":sin(PI*blink/.46),"pose":blend.duplicate(),"span":cam.size,"ms":Time.get_ticks_msec()}
        if i==n-1 or stage=="motion-W" and i==8:
            for k in 2:
                if people[k].visible and layer==0:models[k]["strain"]=people[k].strain()
        if contacts.size():
            var hand_model=people[who]
            var mu=.015 if slippery else .45
            event.pinch={"area_mm2":hand_model.patch,"depth_mm":hand_model.compression,"mu":mu,"limit_n":hand_model.friction_capacity(mu),"required_n":WEIGHT_N,"press":hand_model.pressure,"stroke":grab_t,"carry":hold_t}
            event.points=[triple(contacts[2][0]),triple(contacts[2][1])]
        if capture in ["foot","restore"]:
            for j in 2:
                var toes=people[j]
                var largest=0.
                for k in toes.rig.get_bone_count():
                    if toes.rig.get_bone_name(k).begins_with("Toe"):
                        largest=maxf(largest,rad_to_deg(toes.rig.get_bone_pose_rotation(k).angle_to(Quaternion.IDENTITY)))
                models[j].max_toe=largest
        if capture=="gait":gait_test.save(people,stride,folder.path_join("%04d.surface"%rig_frame),event)
        if capture=="restore":
            for j in 2:
                if people[j].meta.has("knee"):
                    models[j].angles=[]
                    for side in ["L","R"]:models[j].angles.append(preload("res://knee_track.gd").measure(people[j],side))
        if capture=="knee":knee_test.capture(self,event)
        if capture=="foot":foot_test.capture(self,event)
        if capture=="digits":digit_test.capture(self,event)
        if capture=="extremities":distal.capture(self,event)
        if capture=="wrist" and grasp:preload("res://wrist.gd").capture(self,event,i==n-1)
        if capture=="face" or (capture=="full" and stage in ["blink","jaw","saved"]) or capture=="restore":
            for j in 2:
                if people[j].visible and people[j].sex!="Growth":
                    models[j].expression=people[j].expression.capture(people[j])
        if capture=="shoulder" and shoulder.visible:shoulder.capture(event)
        if capture=="flexor":preload("res://flexor_run.gd").snapshot(self,event,i,n)
        if capture=="joint":preload("res://joint.gd").snapshot(self,event)
        if capture=="arm" and i==n-1:preload("res://arm_run.gd").capture(self,event)
        if capture=="thorax":
            event.turn=blend[KEY_Q]*sin(t*5)*.63
            event.clearance=[people[0].curtain_fit,people[1].curtain_fit]
        if capture in ["measure","restore"] and i==n-1:preload("res://measure_run.gd").capture(self,event)
        if capture=="thorax" and i==n-1:preload("res://thorax_run.gd").capture(self,event)
        if capture in ["volume","restore"] and i==n-1:preload("res://volume_run.gd").capture(self,event)
        if capture=="drape":drape_test.snapshot(self,event)
        if capture=="groom":
            event.matte=hair_matte
            event.turn=blend[KEY_Q]*sin(t*5)*.63
            event.uv_mode=alpha
            event.steps=rig_frame-head_clock
        if capture=="cranial":cranial.snapshot(event,i==n-1)
        if capture=="thigh":thigh_test.snapshot(self,event,i==n-1)
        inputs.clear()
        await RenderingServer.frame_post_draw
        var picture=get_viewport().get_texture().get_image()
        var err=picture.save_jpg(folder.path_join("%04d.jpg"%rig_frame),.95)
        if (stage.begins_with("optic-") or stage.begins_with("reverse-") or (i==n-1 and stage.get_slice("-",0) in ["matte","luster","fall"])) and picture.save_png(folder.path_join("%04d.png"%rig_frame))!=OK:push_error("PNG failed")
        if err!=OK:push_error("capture failed")
        emit(event)
        rig_frame+=1
func change(name,value):
    for i in posmod(controls.find(name)-param,controls.size()):tap(KEY_BRACKETRIGHT)
    for i in roundi(absf(value-people[who].val(name))*4):tap(KEY_EQUAL if value>people[who].val(name) else KEY_MINUS)
func both(k):
    tap(k);tap(KEY_TAB);tap(k);tap(KEY_TAB)
var drape_test
var head_clock=0
func groom_suite():
    neutral()
    pair=true
    who=0
    hair_id=[0,0]
    alpha=0
    wardrobe()
    for a in people:a.update_body({})
    for style in [1,2,3]:
        tap(KEY_F6)
        if style==1:await record("bare",2)
        both(KEY_Y)
        for lod in 2:
            var tag=str(style)+"-"+str(lod)
            tap(KEY_O)
            zoom=1.36
            await record("crown-"+tag,3)
            tap(KEY_F6)
            zoom=.86
            for bearing in [0.,.86,1.56,3.14]:
                orbit=bearing-.08
                await record("shape-"+tag+"-"+str(bearing),3)
            zoom=1.56
            for bearing in [0.,.86,1.56,3.14]:
                orbit=bearing-.08
                await record("tips-"+tag+"-"+str(bearing),3)
            zoom=.86
            orbit=0.
            for mode in 4:
                for j in 16:
                    orbit=-.024+.003*j
                    await record("optic-"+tag+"-"+str(mode),1)
                orbit=0.
                for a in people:a.hair.mesh=a.hair_mesh(style,bool(lod),true)
                await record("reverse-"+tag+"-"+str(mode),2)
                tap(KEY_U)
            orbit=0.
            tap(KEY_U);tap(KEY_U);tap(KEY_U)
            tap(KEY_F6);zoom=1.02;orbit=-.08
            await record("luster-"+tag,6)
            tap(KEY_8);await record("matte-"+tag,6);tap(KEY_8)
            zoom=1.56
            await record("fall-"+tag,5)
            zoom=.86;orbit=0.
            for size in [-1,0,1]:
                for i in 2:
                    tap(KEY_0)
                    if size:
                        change("Skull",size)
                        change("SkullDepth",size)
                        change("Ear",size)
                    tap(KEY_TAB)
                for a in people:
                    a.previous=0.;a.angular=0.;a.swing=0.
                head_clock=rig_frame
                tap(KEY_Q)
                var label_text="swing-"+tag+"-"+str(size)
                await record(label_text,12)
                tap(KEY_B);tap(KEY_J)
                await record(label_text,26)
                tap(KEY_Q);tap(KEY_J)
                await record(label_text,34)
            both(KEY_0)
            tap(KEY_U)
            tap(KEY_N)
    both(KEY_Y)
    tap(KEY_F6)
    for amount in [-1,0,1]:
        for i in 2:
            change("Brow",amount);change("Lid",amount)
            tap(KEY_TAB)
        await record("brow-"+str(amount),5)
    both(KEY_0)
    tap(KEY_S);tap(KEY_R)
    await record("shoulder-check",30)
func run_suite():
    await get_tree().process_frame
    if capture=="gait":await gait_test.sample(self)
    elif capture=="cranial":await cranial.sample()
    elif capture=="thigh":
        thigh_test=preload("res://thigh_probe.gd").new()
        await thigh_test.sample(self)
    elif capture=="knee":await knee_test.sample(self)
    elif capture=="foot":await foot_test.sample(self)
    elif capture=="digits":await digit_test.sample(self)
    elif capture=="extremities":await distal.sample(self)
    elif capture=="shoulder":await preload("res://shoulder_run.gd").sample(self)
    elif capture=="flexor":await preload("res://flexor_run.gd").sample(self)
    elif capture=="joint":await preload("res://joint.gd").sample(self)
    elif capture=="arm":await preload("res://arm_run.gd").sample(self)
    elif capture=="wrist":await preload("res://wrist.gd").sample(self)
    elif capture=="measure":await preload("res://measure_run.gd").sample(self)
    elif capture=="thorax":await preload("res://thorax_run.gd").sample(self)
    elif capture=="volume":await preload("res://volume_run.gd").sample(self)
    elif capture=="face":await preload("res://face_run.gd").sample(self)
    elif capture=="bench":await bench()
    elif capture=="drape":
        drape_test=preload("res://drape.gd").new()
        await drape_test.sample(self)
    elif capture=="groom":await groom_suite()
    elif capture=="restore":
        await record("restart",18)
        tap(KEY_TAB);tap(KEY_V)
        await record("other",8)
        tap(KEY_F11)
        await record("reload",15)
    elif capture=="pinch":
        neutral()
        slippery=false
        who=0
        for person in 2:
            tap(KEY_0)
            for lod in 2:
                tap(KEY_G);await record("approach",30)
                zoom=.50
                for j in 18:
                    orbit=lerpf(-.94,1.64,j/17.)
                    await record("pad",1)
                tap(KEY_SPACE);tap(KEY_K)
                await record("lift",26)
                tap(KEY_G);await record("release",30)
                tap(KEY_G);tap(KEY_N)
            tap(KEY_I);tap(KEY_G);await record("slick",30)
            tap(KEY_K);await record("denied",5)
            tap(KEY_G);tap(KEY_I)
            for option in ["Hand","Digits","combined"]:
                tap(KEY_0)
                if option=="combined":
                    change("Digits",-.75);change("Hand",.75)
                else:change(option,1.)
                tap(KEY_G);await record(option,27)
                tap(KEY_K);await record(option+"-move",25)
                tap(KEY_G);await record(option+"-drop",26)
                tap(KEY_G)
            tap(KEY_0);tap(KEY_TAB)
    elif capture=="probe":
        await record("probe",4)
    else:
        neutral()
        pair=true;who=0
        for i in 8:
            tap(KEY_F2+i)
            await record(VIEWS[i],9)
        tap(KEY_F2)
        for i in 4:
            tap(KEY_L);await record(LAYERS[layer],8)
        tap(KEY_F5);tap(KEY_L)
        await record("bone-angle",6)
        tap(KEY_L);await record("muscle-angle",6)
        tap(KEY_L);await record("support-angle",6)
        tap(KEY_L);tap(KEY_F2)
        drag();await record("orbit",8)
        tap(KEY_SPACE);await record("reset",4)
        for k in [KEY_W,KEY_W,KEY_C,KEY_C,KEY_R,KEY_T,KEY_T,KEY_R]:
            tap(k)
            await record("motion-"+OS.get_keycode_string(k),36 if k==KEY_W and not modes[KEY_W] else 18)
        tap(KEY_F7);tap(KEY_H)
        await record("close",16)
        tap(KEY_H);await record("open",16)
        tap(KEY_F6);tap(KEY_B)
        await record("blink",17)
        tap(KEY_J);await record("jaw",16)
        tap(KEY_J);await record("idle",13)
        for person in 2:
            for lod in 2:
                tap(KEY_G);await record("reach",30)
                tap(KEY_K);await record("carry",26)
                tap(KEY_G);await record("release",30)
                tap(KEY_G);tap(KEY_N)
            tap(KEY_TAB)
        tap(KEY_V);tap(KEY_F2)
        tap(KEY_F3);tap(KEY_C)
        await record("squat-side",18)
        tap(KEY_C);await record("rise-side",12)
        tap(KEY_A);await record("growth",9)
        tap(KEY_F3);tap(KEY_W);await record("growth-walk",18)
        tap(KEY_A)
        both(KEY_X)
        await record("forearm",10)
        tap(KEY_R);tap(KEY_T)
        await record("forearm-raised",14)
        tap(KEY_N)
        await record("forearm-far",7)
        tap(KEY_N);both(KEY_X)
        for name in ["Height","Shoulders","Biceps","Fat"]:
            change(name,.5);await record(name+"-mid",5)
            change(name,1.);await record(name+"-end",6)
            tap(KEY_0)
        for name in ["Biceps","Pectoral","Glute","Quadriceps"]:change(name,1.)
        await record("muscular",8)
        tap(KEY_L);tap(KEY_L)
        await record("trained-muscle",6)
        tap(KEY_L);tap(KEY_L)
        change("Fat",1.)
        await record("muscle-fat",8)
        tap(KEY_L);tap(KEY_L);tap(KEY_L)
        await record("adipose",6)
        tap(KEY_L)
        change("Distribution",-.75)
        await record("distribution",8)
        tap(KEY_0);tap(KEY_TAB)
        for key in ["Height","Pelvis","Femur","RibDepth","Shoulders","Deltoid","Chest","Abdominal","Fat","FootWidth"]:
            change(key,-.5 if key in ["RibDepth","Femur","Shoulders"] else .75)
        await record("heldout",10)
        tap(KEY_0)
        change("Age",1.)
        change("Posture",.75)
        change("Asymmetry",1.)
        await record("older",8)
        tap(KEY_0)
        tap(KEY_F7)
        change("Hand",1.)
        change("Digits",1.)
        await record("hand-mix",7)
        tap(KEY_0);tap(KEY_F8)
        change("FootWidth",1.)
        change("Toes",1.)
        await record("foot-mix",7)
        tap(KEY_0);tap(KEY_F6)
        for k in ["Skull","Cheek","Jaw","Ear","Lid","Brow","Nose","Lip"]:
            change(k,1.);await record(k,4)
        change("Skull",-1.)
        await record("face-mix",7)
        await record("bare",6)
        both(KEY_Y)
        tap(KEY_F5);await record("short-body",8)
        tap(KEY_F6)
        both(KEY_Y);both(KEY_Y);both(KEY_Y)
        for style in 3:
            both(KEY_Y)
            await record("hair-"+str(style+1),10)
            if style==1:
                tap(KEY_P);await record("simplified",7)
                tap(KEY_P);await record("detailed",7)
                for alpha_mode in 4:
                    tap(KEY_U)
                    await record("alpha-"+str(alpha),7)
                    for j in 12:
                        orbit=float(j)*.018
                        await record("sweep-"+str(alpha),1)
                    orbit=0.
                tap(KEY_N);await record("far-hair",8);tap(KEY_N)
                tap(KEY_F5);await record("long-body",8)
                tap(KEY_F3);await record("long-side",8)
                tap(KEY_F4);await record("long-back",8)
                tap(KEY_F6);tap(KEY_B);tap(KEY_J);tap(KEY_Q)
                await record("turn",34)
                tap(KEY_Q);tap(KEY_J)
                await record("settle",26)
        tap(KEY_F5);await record("curl-body",9)
        change("Fat",.5)
        tap(KEY_G)
        await record("pre-save",27)
        tap(KEY_F5);tap(KEY_B)
        await record("closing",4)
        tap(KEY_F10)
        await record("saved",6)
        var x=config()
        var original=FileAccess.get_file_as_bytes(profile)
        var bad=x.duplicate(true)
        bad.hair[0]=42
        var rejected=not save_profile(bad)
        bad=x.duplicate(true);bad.alpha=4
        rejected=rejected and not save_profile(bad)
        bad=x.duplicate(true);bad.models[0]["Height"]=8
        rejected=rejected and not save_profile(bad)
        emit({"event":"invalid","rejected":rejected,"unchanged":original==FileAccess.get_file_as_bytes(profile)})
    FileAccess.open(folder.path_join("finished.txt"),FileAccess.WRITE).store_string(str(rig_frame))
func bench():
    measurement=true
    active.text="BENCH   /   "+BUILD
    neutral()
    for a in people:a.hide()
    var batch=[]
    for i in 12:
        var a=Actor.new()
        add_child(a)
        a.setup("M" if i<4 or i%2==0 else "F")
        batch.append(a)
    cam.h_offset=0
    cam.position=Vector3(0,1,5)
    cam.look_at(Vector3(0,1,0))
    for name in ["near","short","long","dither","blend","fringe","curl","far-curl","far-bare","far","same4","mixed4","outside4","edit1","rebind1","toLow","toFull","fringe4","curl4","curl8"]:
        status.text=name
        var crowd=name in ["same4","mixed4","outside4","edit1","rebind1","toLow","toFull","fringe4","curl4","curl8"]
        var count=8 if name in ["outside4","curl8"] else 4 if crowd else 1
        cam.size=5.8 if name.begins_with("far") else 3.1 if crowd else 2.23
        var active_set=[]
        for a in batch:a.hide()
        for j in count:
            var diverse=crowd and name!="same4"
            var a=batch[j+(4 if diverse else 0)]
            a.show()
            a.far_view=name.begins_with("far") or (name=="toFull" and j==0)
            a.update_body({"Biceps":j*.12,"Fat":-.09*j,"Shoulders":.09*j} if diverse else {})
            var style=0 if name in ["near","far-bare"] else 1 if name=="short" else 3 if name.contains("curl") else 2
            var opacity=3 if style==3 or name.begins_with("fringe") else 1 if name=="dither" else 2 if name=="blend" else 0
            a.dress(style,opacity)
            a.position.x=(j-1.5)*1.13 if crowd and j<4 else (34+j if j>=4 else 0)
            active_set.append(a)
        FileAccess.open(folder.path_join("stage.txt"),FileAccess.WRITE).store_string(name)
        var times=[]
        var last_time=Time.get_ticks_usec()
        var edit_ms=0.
        stride.reset()
        for i in 182:
            stride.tick(1./60.,true)
            for a in active_set:
                a.speed=clampf((Time.get_ticks_usec()-last_time)*.000001,.002,.035)
                a.pose(stride.signal_arm,0.,0.,0.,0.,0.,0.,.28*sin(i*.047),null,0.,0.,stride)
            if name in ["toLow","toFull"] and i==110:
                var start_lod=Time.get_ticks_usec()
                var target=active_set[0]
                target.far_view=not target.far_view
                target.set_layer(0)
                target.dress(2,0)
                target.pose(stride.signal_arm,0.,0.,0.,0.,0.,0.,.28*sin(i*.047),null,0.,0.,stride)
                edit_ms=(Time.get_ticks_usec()-start_lod)*.001
            if name in ["edit1","rebind1"] and i==110:
                var start_edit=Time.get_ticks_usec()
                active_set[0].update_body({"Biceps":.87} if name=="edit1" else {"UpperArm":.75,"Forearm":-.5,"Shoulders":.5,"TrunkLength":.25,"Wrist":.5})
                edit_ms=(Time.get_ticks_usec()-start_edit)*.001
            await RenderingServer.frame_post_draw
            var now=Time.get_ticks_usec()
            if i>=42:times.append((now-last_time)*.001)
            last_time=now
        var sorted=times.duplicate()
        sorted.sort()
        emit({"event":"bench","name":name,"count":count,"offscreen":maxi(0,count-4),"size":triple(Vector3(get_viewport().size.x,get_viewport().size.y,0)),"median":(sorted[69]+sorted[70])*.5,"p95":sorted[132],"max":sorted[-1],"edit":edit_ms,"samples":times,"vram_engine":RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)})
        get_viewport().get_texture().get_image().save_jpg(folder.path_join(name+".jpg"),.95)
        for i in 600:
            if FileAccess.file_exists(folder.path_join(name+".done")):break
            await get_tree().process_frame
