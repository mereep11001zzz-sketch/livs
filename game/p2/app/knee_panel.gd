extends Control
# This panel measures the final local rotations. None of its readouts drive the rig.
var room
const INK=Color("e2edf5")
const SUB=Color("98afc8")
const MINT=Color("75ebca")
const SUN=Color("ffc581")

func text_at(x,y,s,size=14,color=INK):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,size,color)

var angle_id=0
func _draw():
    draw_rect(Rect2(0,0,267,454),Color("101e2e"))
    text_at(20,25,"LEFT    /    "+["Profile","Oblique","Front"][angle_id],16,MINT)
    text_at(20,52,"T   Camera          L   Layers")
    for k in 3:
        var x=20+76*k
        var ink=MINT if room.layer==k else SUB
        draw_rect(Rect2(x,75,68,3),ink)
        text_at(x,101,["Skin","Bone","Extensor"][k],14,ink)
    text_at(20,143,"FLEXION    /    Relative to thigh",14,SUB)
    text_at(55,173,"Knee",14,SUB)
    text_at(126,173,"Patella",14,SUN)
    text_at(205,173,"mm",14,SUB)
    for i in 2:
        var a=room.people[i]
        var y=204+28*i
        text_at(20,y,a.sex,15,MINT if room.who==i else INK)
        if not a.visible:continue
        var d=preload("res://knee_track.gd").measure(a,"L")
        text_at(55,y,"%4.1f°"%d[0],16)
        text_at(126,y,"%4.1f°"%d[1],16,SUN)
        text_at(202,y,"%4.1f"%d[2],16)
    text_at(20,262,"mm   Apex to tibial tuberosity",14,SUB)
    text_at(20,305,"W   Walk / stop     N   Near / far")
    text_at(20,333,"6   Speed     /    "+["1x","0.25x","Paused"][room.cadence],14,SUN)
    text_at(20,372,"Tab   M / F          V   Pair / Solo")
    text_at(20,398,"Wheel   Zoom     Space   Reset")
    text_at(20,427,"[  ]   Parameter      −  +   Edit")
