extends Control
# On-demand motion readout. All values except scheduled phase are measured.
var room
var history=[]
var current=-1
const INK=Color("e1edf7")
const MUTED=Color("95aebf")
const MINT=Color("75ebca")
const SUN=Color("ffc581")
func ink(x,y,text,px=14,color=INK):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),text,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)
func take():
    if not visible:return
    if current!=room.who:
        history.clear()
        current=room.who
    var person=room.people[current]
    history.append(Vector2(person.support[1],person.support[0])*1000)
    if history.size()>110:history.pop_front()
    queue_redraw()
func _draw():
    if current<0:return
    var a=room.people[current]
    var walk=room.stride
    var x=a.pivot("Root").origin.x*1000.
    draw_rect(Rect2(0,0,267,454),Color("101e2e"))
    ink(20,25,"WALK   /   "+["IDLE","START","STRIDE","STOP"][walk.state],16,MINT)
    ink(20,49,"W   Walk / stop       3   Return",14)
    ink(20,70,"F3   Side    F5   3/4    F8   Feet",14)
    ink(20,103,"FOOT CLEARANCE    mm",13,MUTED)
    draw_rect(Rect2(22,117,220,78),Color("192f43"))
    for j in 3:
        var y=194-j*34
        draw_line(Vector2(22,y),Vector2(242,y),Color("355069"))
    for i in 2:
        var color=MINT if i==0 else SUN
        var line=PackedVector2Array()
        for j in history.size():line.append(Vector2(241-2*(history.size()-1-j),194-.85*clampf(history[j][i],0.,89.)))
        if line.size()>1:draw_polyline(line,color,2.,true)
        var y=242+i*23
        ink(21,y,"L" if i==0 else "R",15,color)
        ink(46,y,"Stance" if walk.planted(1 if i==0 else -1) else "Swing",14,color)
        var k=2 if i==0 else 0
        ink(132,y,"%5.1f"%(1000*a.region_height[k]))
        ink(196,y,"%5.1f"%(1000*a.region_height[k+1]))
    ink(134,218,"Heel",13,MUTED)
    ink(199,218,"Fore",13,MUTED)
    ink(20,302,"PELVIS    /    lateral",13,MUTED)
    ink(167,302,"%+.1f mm"%x,14)
    draw_line(Vector2(40,327),Vector2(221,327),Color("40596b"),3.)
    ink(20,332,"R",13,SUN)
    ink(231,332,"L",13,MINT)
    draw_line(Vector2(131,320),Vector2(131,334),MUTED)
    draw_circle(Vector2(131+clampf(1.72*x,-90,90),327),5,MINT if x>0 else SUN)
    ink(20,365,"Pelvis yaw")
    ink(175,365,"%+.1f°"%rad_to_deg(a.pivot("Root").basis.get_euler().y))
    ink(20,389,"Chest yaw")
    ink(175,389,"%+.1f°"%rad_to_deg(a.pivot("Ribs").basis.get_euler().y))
    ink(20,429,"Tab  M / F       N   Near / far",14,MUTED)
