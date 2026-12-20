extends Control
# Display measurements from the current pose. This control never drives a bone.
var room
var view_index=0
const HI=Color("75ebca")
const SUB=Color("98afc8")
const INK=Color("e2edf5")
const WARM=Color("ffc581")

func stop():
    if not visible:return
    hide()
    room.layer=0
    room.orbit=0.
    room.zoom=1.
    for a in room.people:
        a.hand_detail(false)
        a.set_layer(0)

func handle(k):
    if visible:
        if k==KEY_L:
            var a=room.people[room.who]
            if not a.special:
                room.layer=1-room.layer
                a.set_layer(room.layer)
            return true
        if k==KEY_T:
            view_index=(view_index+1)%3
            room.orbit=0.
            return true
        if k==KEY_9:
            stop()
            return true
        if k in [KEY_D,KEY_E,KEY_M,KEY_G,KEY_F,KEY_F5,KEY_F11]:stop()
    elif room.grasp in [1,2,5] and k==KEY_9:
        room.joint.close(room)
        room.view=8
        room.arm_view=false
        room.elbow_view=false
        room.measured=false
        view_index=0
        room.orbit=0.
        room.zoom=1.
        show()
        return true
    return false

static func read(a):
    var e=a.pivot("ForeL").origin
    var w=a.pivot("HandL").origin
    var h=a.pivot("Digit2L").origin
    var out=[rad_to_deg((w-e).angle_to(h-w))]
    for bone in ["Digit0L","Mcp0L","Tip0L"]:
        var q=a.rig.get_bone_pose_rotation(a.rig.find_bone(bone))
        out.append(rad_to_deg(q.angle_to(Quaternion.IDENTITY)))
    out.append(preload("res://digit_panel.gd").thumb_bend(a))
    return out

func label_at(x,y,s,color=INK,sz=14):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,color)

func _draw():
    var a=room.people[room.who]
    var values=read(a)
    draw_rect(Rect2(Vector2.ZERO,size),Color("101e2e"))
    label_at(20,23,"PINCH    /    "+["Pads","Profile","Reverse"][view_index],HI,16)
    label_at(20,52,"9    Return       T    View")
    label_at(20,74,"N    Near / far" if a.special else "L    Skin / bones     N    Near / far")
    label_at(20,96,"K    Carry          G    Release")
    label_at(20,136,"AXIS ANGLE",SUB,13)
    for i in 2:
        label_at(20,162+24*i,["Wrist","Thumb bend"][i])
        label_at(174,162+24*i,"%5.1f°"%values[4*i],WARM)
    label_at(20,223,"THUMB   /   LOCAL ROTATION",SUB,13)
    for i in 3:
        var y=251+27*i
        label_at(20,y,["CMC","MCP","IP"][i])
        draw_rect(Rect2(74,y-7,86,4),Color("304660"))
        draw_rect(Rect2(74,y-7,86*minf(1.,values[i+1]/135.),4),HI)
        label_at(174,y,"%5.1f°"%values[i+1])
    label_at(20,342,"PAD CONTACT",SUB,13)
    label_at(109,369,"Gap mm",SUB,13)
    label_at(180,369,"Area mm²",SUB,13)
    for i in 2:
        var y=397+26*i
        label_at(20,y,["Thumb","Index"][i])
        var mm=room.contacts[0][i]*1000.
        if absf(mm)<.0005:mm=0.
        label_at(102,y,"%+7.3f"%mm if absf(mm)<100. else "     —")
        label_at(184,y,"%6.1f"%a.patch[i],HI)
