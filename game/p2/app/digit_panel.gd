extends Control
# This panel measures the final local rotations. None of its readouts drive the rig.
var room
const INK=Color("e2edf5")
const SUB=Color("98afc8")
const MINT=Color("75ebca")
const SUN=Color("ffc581")

func text_at(x,y,s,size=14,color=INK):
    draw_string(ThemeDB.fallback_font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,size,color)

static func names(i):
    var n=str(i)+"L"
    return ["Digit0L","Mcp0L","Tip0L"] if i==0 else ["Digit"+n,"Tip"+n,"Dip"+n]

static func angles(a):
    var rows=[]
    for j in 5:
        var row=[]
        for name in names(j):
            var q=a.rig.get_bone_pose_rotation(a.rig.find_bone(name))
            row.append(rad_to_deg(q.angle_to(Quaternion.IDENTITY)))
        rows.append(row)
    return rows

# Skeleton-space included angle, independent of the local rotation readouts.
static func thumb_bend(a):
    var base=a.pivot("Digit0L").origin
    var knuckle=a.pivot("Mcp0L").origin
    var ip=a.pivot("Tip0L").origin
    return rad_to_deg((knuckle-base).angle_to(ip-knuckle))

func _draw():
    var a=room.people[room.who]
    var rows=angles(a)
    draw_rect(Rect2(0,0,267,454),Color("101e2e"))
    text_at(20,24,"LEFT HAND    /    "+a.sex,16,MINT)
    text_at(20,48,"H   Open / curl      4   Return")
    text_at(20,69,",  .   Step curl      L    Bones" if not (room.people[0].special or room.people[1].special) else ",  .   Step curl      X   Base")
    text_at(20,103,"CLOSURE",13,SUB)
    var f=room.blend.get(KEY_H,0.)
    draw_rect(Rect2(21,116,223,5),Color("314b65"))
    draw_rect(Rect2(21,116,223*f,5),MINT)
    text_at(195,103,"%3d %%"%roundi(f*100))
    text_at(20,155,"LOCAL ROTATION",13,SUB)
    for j in 3:
        text_at(101+50*j,180,["MCP","PIP","DIP"][j],13,SUB)
        text_at(101+50*j,344,["CMC","MCP","IP"][j],13,SUB)
    for i in 5:
        var y=370 if i==0 else 180+i*30
        text_at(20,y,["Thumb","Index","Middle","Ring","Little"][i])
        for j in 3:
            var x=101+50*j
            var color=SUN if j==2 else MINT
            text_at(x,y,"%3d°"%roundi(rows[i][j]),14)
            draw_rect(Rect2(x,y+6,36,2),Color("304660"))
            draw_rect(Rect2(x,y+6,36*minf(1.,rows[i][j]/90.),2),color)
    text_at(20,395,"Thumb bend       %5.1f°"%thumb_bend(a),14,SUN)
    text_at(20,417,"Tab   M / F      Drag R   Orbit",14,SUB)
    text_at(20,437,"N   Near / far    V   Pair / solo",14,SUB)
