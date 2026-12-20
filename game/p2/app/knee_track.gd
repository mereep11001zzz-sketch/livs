extends RefCounted
# All positions are metres in the local femoral frame. Use the final
# IK rotation, not the squat input. Constrain the apex to the arc of
# the tibial tuberosity at constant ligament landmark distance.
static func solve(a,side,d):
    var shin="Shin"+side
    var cap="Patella"+side
    var lower=a.rig.get_bone_pose_rotation(a.rig.find_bone(shin))
    var turn=Quaternion.IDENTITY.slerp(lower,.66)
    var axis=lower*Vector3.UP
    var angle=maxf(0.,atan2(axis.z,axis.y))
    var k=a.meta.knee
    var center=a.rest[cap]-a.rest[shin]
    var tip=center+Vector3(0,-k.height,-.002)
    var tub=a.vec(k.tubercle)*Vector3(d,1,1)
    var length=tip.distance_to(tub)
    var horizontal=-.001*smoothstep(0.,.524,angle)+.002*smoothstep(.524,1.571,angle)
    var offset=Vector3(d*horizontal,0,-.005*pow(minf(angle/1.48,1.12),2))
    var delta=turn.inverse()*(lower*tub)-tip-offset
    offset.y=delta.y+sqrt(maxf(0.,length*length-delta.z*delta.z-delta.x*delta.x))
    a.rig.set_bone_pose_rotation(a.rig.find_bone("Wrap"+side),Quaternion.IDENTITY.slerp(lower,.5))
    a.rig.set_bone_pose_rotation(a.rig.find_bone(cap),turn)
    a.translate_joint(cap,turn*(center+offset)-center)
    # Read final flexion separately on each side, including unloaded swing.
    var i=0 if d==1 else 2
    var t=clampf(angle/1.48,0.,1.)
    a.flex_weights[i]=t
    a.flex_weights[i+1]=4.*t*(1.-t)

static func measure(a,side):
    var d=1 if side=="L" else -1
    var shin=a.pivot("Shin"+side)
    var thigh=a.pivot("Thigh"+side)
    var cap=a.pivot("Patella"+side)
    var low=shin*(a.vec(a.meta.knee.tubercle)*Vector3(d,1,1))
    var high=cap*Vector3(0,-a.meta.knee.height,-.002)
    var q=thigh.basis.inverse()
    var axis=q*shin.basis.y
    var p=q*cap.basis.y
    return [rad_to_deg(atan2(axis.z,axis.y)),rad_to_deg(atan2(p.z,p.y)),1000*low.distance_to(high)]
