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
    text_at(20,191,"DISTANCE TO FLOOR    /    mm",13,SUB)
    text_at(72,216,"Heel",14,SUB)
    text_at(149,216,"Forefoot",14,SUB)
    for i in 2:
        var a=room.people[i]
        var y=243+25*i
        text_at(20,y,a.sex,15,MINT if room.who==i else INK)
        if not a.visible:continue
        for j in 2:
            var d=a.region_height[2+j]*1000.
            text_at(72+77*j,y,"%5.1f"%d,16,SUN if absf(d)>2 else MINT)
    var pick=room.digit_selection
    var tag="All" if pick==0 else str(pick)
    var a0=room.people[room.who]
    var joint=a0.rig.find_bone("Toe"+str(maxi(1,pick))+"L")
    var angle=rad_to_deg(a0.rig.get_bone_pose_rotation(joint).angle_to(Quaternion.IDENTITY))
    text_at(20,302,"TOE    "+tag+"     /     MTP   %4.1f°"%angle,15,MINT)
    text_at(20,325,"←  →   Select     ↑ Lift    ↓ Curl")
    text_at(20,355,"W   Walk / stop     C   Squat")
    text_at(20,381,"6   Speed     /    "+["1x","0.25x","Paused"][room.cadence],14,SUN)
    text_at(20,407,"Tab   M / F        Drag R   Orbit")
    text_at(20,433,"[  ]   Parameter      −  +   Edit")
