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
var origin=[Vector3.ZERO,Vector3.ZERO]
func _draw():
    draw_rect(Rect2(0,0,267,454),Color("101e2e"))
    text_at(20,25,"LEFT FOOT    /    "+["Medial","Sole","Dorsal"][angle_id],16,MINT)
    text_at(20,55,"T   Camera         5   Return")
    text_at(20,79,"L   Layers           N   Near / far")
    text_at(20,115,"PLANTAR SECTION",13,SUB)
    for k in 4:
        var x=20+57*k
        var ink=MINT if room.layer==k else SUB
        draw_rect(Rect2(x,129,50,3),ink)
        text_at(x,155,["Skin","Bone","Flexor","Pads"][k],13,ink)
    text_at(20,199,"DISTANCE TO FLOOR    /    mm",13,SUB)
    text_at(72,230,"Heel",14,SUB)
    text_at(149,230,"Forefoot",14,SUB)
    for i in 2:
        var a=room.people[i]
        var y=262+32*i
        text_at(20,y,a.sex,15,MINT if room.who==i else INK)
        if not a.visible:continue
        for j in 2:
            var d=a.region_height[2+j]*1000.
            text_at(72+77*j,y,"%5.1f"%d,16,SUN if absf(d)>2 else MINT)
    text_at(20,335,"W   Walk / stop     C   Squat")
    text_at(20,361,"Tab   M / F            V   Pair / solo")
    text_at(20,387,"Drag R   Orbit       Space   Reset")
    text_at(20,413,"[  ]   Parameter      −  +   Edit")
    text_at(20,439,"0   Reset selected body",14,SUB)
