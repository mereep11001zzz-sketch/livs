extends Control
# Render final pivots in the camera actually used by the room.
var room
const AXIS=Color("123141")
const ARM=Color("ffd07a")
const LEG=Color("62eee1")
const BODY=Color("e4f0f5")
var font=ThemeDB.fallback_font
func link(points,p,q,c):
    if not points.has(p) or not points.has(q):return
    draw_line(points[p],points[q],AXIS,4,true)
    draw_line(points[p],points[q],c,1.6,true)
func chain():
    var a=room.people[room.who]
    var axes=["ArmL","ForeL","HandL","Digit2L"]
    var p={}
    var screen={}
    for n in axes:
        p[n]=a.to_global(a.pivot(n).origin)
        screen[n]=room.cam.unproject_position(p[n])
    var angle=rad_to_deg((p.HandL-p.ForeL).angle_to(p.Digit2L-p.HandL))
    for j in 3:
        link(screen,axes[j],axes[j+1],LEG if j==2 else ARM)
    for n in axes:
        draw_circle(screen[n],5,AXIS,true,-1,true)
        draw_circle(screen[n],3,LEG if n=="Digit2L" else ARM,true,-1,true)
    draw_rect(Rect2(20,555,290,73),Color("0c2032f7"))
    draw_rect(Rect2(20,555,3,73),LEG)
    draw_string(font,Vector2(35,580),"FOREARM   /   PALM     %5.1f°"%angle,HORIZONTAL_ALIGNMENT_LEFT,-1,17,LEG)
    draw_string(font,Vector2(35,609),"ARM   %.1f    FORE   %.1f mm"%[1000*p.ArmL.distance_to(p.ForeL),1000*p.ForeL.distance_to(p.HandL)],HORIZONTAL_ALIGNMENT_LEFT,-1,14,ARM)
func _draw():
    if room.grasp:
        chain()
        return
    var cam=room.cam
    for i in 2:
        var a=room.people[i]
        if not a.visible:continue
        var positions={}
        var projected={}
        for n in ["Root","Spine","Ribs","Neck","ArmL","ArmR","ForeL","ForeR","HandL","HandR","ThighL","ThighR","ShinL","ShinR","FootL","FootR"]:
            if not a.rest.has(n):continue
            positions[n]=a.to_global(a.pivot(n).origin)
            if not cam.is_position_behind(positions[n]):projected[n]=cam.unproject_position(positions[n])
        for side in ["L","R"]:
            link(projected,"Arm"+side,"Fore"+side,ARM)
            link(projected,"Fore"+side,"Hand"+side,ARM)
            link(projected,"Thigh"+side,"Shin"+side,LEG)
            link(projected,"Shin"+side,"Foot"+side,LEG)
        for edge in [["Neck","Ribs"],["Ribs","Spine"],["Spine","Root"],["ArmL","ArmR"],["ThighL","ThighR"]]:
            link(projected,edge[0],edge[1],BODY)
        for n in projected:
            var c=ARM if n.begins_with("Arm") or n.begins_with("Fore") or n.begins_with("Hand") else LEG if n.begins_with("Thigh") or n.begins_with("Shin") or n.begins_with("Foot") else BODY
            draw_circle(projected[n],4.3,AXIS,true,-1,true)
            draw_circle(projected[n],2.6,c,true,-1,true)
        var x=18+433*i if room.pair else 234
        draw_rect(Rect2(x,592,416,49),Color("0c2032f7"))
        draw_rect(Rect2(x,592,3,49),LEG if i==room.who else Color("426381"))
        var arm=positions.ArmL.distance_to(positions.ForeL)*1000
        var fore=positions.ForeL.distance_to(positions.HandL)*1000
        var thigh=positions.ThighL.distance_to(positions.ShinL)*1000
        var shin=positions.ShinL.distance_to(positions.FootL)*1000
        draw_string(font,Vector2(x+13,612),"%s    /    UPPER  %.1f     FORE  %.1f     mm"%[a.sex,arm,fore],HORIZONTAL_ALIGNMENT_LEFT,-1,14,ARM)
        draw_string(font,Vector2(x+13,632),"THIGH  %.1f     SHIN  %.1f     HIPS  %.1f"%[thigh,shin,positions.ThighL.distance_to(positions.ThighR)*1000],HORIZONTAL_ALIGNMENT_LEFT,-1,14,LEG)
