extends SceneTree
# Probe the existing thumb chain after skinning, without altering a saved profile.
const PROP=Vector3(.255,1.07,.355)
const HALF=Vector3(.016,.018,.0425)
const HAND=["Hand","PalmDepth","Digits","FingerPad","Thenar"]
var file
func _initialize():call_deferred("run")

func angle(a,b):return rad_to_deg(a.angle_to(b))

func inspect(a,label,stage,center):
    var distal=(a.rest.Tip0L-a.rest.Mcp0L).normalized()
    var proximal=(a.rest.Mcp0L-a.rest.Digit0L).normalized()
    var metacarpal=a.pivot("Digit0L")
    var base=a.pivot("Mcp0L")
    var tip=a.pivot("Tip0L")
    var joint=(metacarpal.basis.inverse()*base.basis).orthonormalized()
    var rot=joint.get_rotation_quaternion()
    var projected=Vector3(rot.x,rot.y,rot.z).dot(distal)
    var twist=rad_to_deg(2.*atan2(absf(projected),absf(rot.w)))
    var entries=[a.sex,int(a.far_view),label,stage,angle(proximal,distal),angle(base.origin-metacarpal.origin,tip.origin-base.origin),angle(rot,Quaternion.IDENTITY),angle(distal,joint*distal),twist]
    for name in ["Digit0L","Tip0L","Dip1L"]:
        entries.append(angle(a.rig.get_bone_pose_rotation(a.rig.find_bone(name)),Quaternion.IDENTITY))
    if center!=null:
        var result=a.contacts(center,HALF)
        entries.append_array([result[1],result[0][0]*1000.,result[0][1]*1000.,a.patch[0],a.patch[1]])
        var tr=a.transforms()
        var lod=int(a.far_view)
        var tally=[Vector3.ZERO,Vector3.ZERO]
        for face in a.hand_tri[lod]:
            var group=face[3]
            if group>=2:continue
            var d=1-2*group
            var poly=[]
            for k in 3:poly.append(a.to_global(a.deform(face[k],tr))-center)
            if (poly[2]-poly[0]).cross(poly[1]-poly[0]).normalized().x*d>=-.8:continue
            var area=a.area_mm2(poly,HALF,d)
            if area==0:continue
            # Remove the contact corrective only for this diagnostic. The
            # contributing material triangles and their area weights stay fixed.
            var press=a.pressure
            a.pressure=0.
            for k in 3:poly[k]=a.to_global(a.deform(face[k],tr))-center
            a.pressure=press
            tally[group]+=area*(poly[2]-poly[0]).cross(poly[1]-poly[0]).normalized()
        for i in 2:
            entries.append(angle(tally[i],Vector3.LEFT if i==0 else Vector3.RIGHT) if tally[i].length()>.001 else "")
    else:entries.append_array(["","","","","","",""])
    file.store_csv_line(PackedStringArray(entries))

func run():
    file=FileAccess.open(OS.get_environment("LIVS_THUMB"),FileAccess.WRITE)
    file.store_csv_line("tag lod edit stage rest_bend bend mcp_total swing twist cmc ip index_dip hits thumb_gap_mm index_gap_mm thumb_area index_area thumb_normal_deg index_normal_deg".split(" "))
    var cases={"base":{},"mix":{"Hand":.75,"Digits":-.75,"Thenar":1.,"PalmDepth":-.5,"FingerPad":.5}}
    for name in HAND:
        for w in [-1.,1.]:cases[name+str(w)]={name:w}
    for s in ["M","F","MX","FX"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(s)
        a.position.z=.08
        a.speed=1./30.
        for lod in 2:
            a.far_view=bool(lod)
            for label in cases:
                a.update_body(cases[label])
                for k in [0.,.5,1.]:
                    a.pose(0.,0.,0.,0.,k,0.,0.,0.)
                    inspect(a,label,"curl"+str(k),null)
                for k in [.34,.57,.73,.86,.94,.98,1.]:
                    a.move_hand(PROP,k)
                    inspect(a,label,"reach"+str(k),PROP)
                var offset=PROP-a.to_global(a.pivot("HandL").origin)
                a.move_hand(PROP+Vector3(-.062,.095,.042),1.)
                inspect(a,label,"carry",a.to_global(a.pivot("HandL").origin)+offset)
        print(s," complete")
        a.free()
    file.close()
    quit()
