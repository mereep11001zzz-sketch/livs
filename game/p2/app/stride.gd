extends RefCounted

# Fixed world-space footprints shared by the two comparison lanes.
# Forward is +Z. L is positive X. Contact is scheduled before posing.
enum { IDLE, START, STRIDE, FINISH }
const STEP=.396
const SECONDS=.52
var state=IDLE
var phase=0.
var station=0.
var travel=0.
var side=1
var swing_phase=0.
var swing_z=0.
var swing_y=0.
var pitch=0.
var transfer=0.
var weight=0.
var signal_arm=0.
var pulse=0.
var length=STEP

func reset():
    state=IDLE
    phase=0.
    station=0.
    side=1
    sample()

func tick(dt,walking,short_step=false):
    if state==IDLE and walking:
        state=START
        length=STEP*(.69 if short_step else 1.)
    if not walking and phase<(.155 if state==START else .1):
        # A short tap can settle before swing advances horizontally.
        if state==START:
            phase=maxf(0.,phase-dt/SECONDS)
            if phase==0.:state=IDLE
            sample()
            return
        if state==STRIDE:state=FINISH
    if state!=IDLE:
        phase+=dt/SECONDS
        while phase>=1.:
            phase-=1.
            if state==FINISH:
                state=IDLE
                phase=0.
                break
            station+=length
            side=-side
            state=STRIDE if walking else FINISH
    sample()

func sample():
    var u=phase
    var lead=.5*length
    if state==START:
        travel=station+lead*u*u
        weight=smoothstep(.0,.78,u)
    elif state==STRIDE:
        travel=station+lead*(2.*u-1.)
        weight=1.
    elif state==FINISH:
        travel=station-lead*(1.-u)*(1.-u)
        weight=smoothstep(.0,.78,1.-u)
    else:
        travel=station
        weight=0.
    swing_phase=clampf((u-.10)/.8,.0,1.)
    var v=swing_phase
    var rise=sin(PI*v)
    # Cap peak ankle speed without moving the foot before lift-off.
    var t=clampf((v-.076)/.848,0.,1.)
    var ramp=.294
    var a=minf(t,1.-t)
    var dist=(a*a/(2.*ramp) if a<ramp else a-.5*ramp)/(1.-ramp)
    var swing=dist if t<.5 else 1.-dist
    var from_z=0. if state==START or state==IDLE else -length
    var to_z=0. if state==FINISH or state==IDLE else length
    swing_z=lerpf(from_z,to_z,swing)
    # Toe down in early swing, dorsiflex in preparation for heel contact.
    var arc=rise*rise
    var ease=smoothstep(.06,.93,v)
    # Keep the distal edge clear before the ankle accelerates. Shift the
    # lift peak toward early swing so the advancing knee trails off smoothly.
    pitch=arc*lerpf(.39,-.255,ease)*smoothstep(.0,.15,v)*smoothstep(0.,.13,1.-v)
    var height=sin(PI*pow(v,.85))
    swing_y=height*height*(.078+.012*cos(v*PI))
    pulse=sin(PI*u)
    transfer=side*pulse
    if state==START:transfer*=smoothstep(0.,.27,u)
    if state==FINISH:transfer*=smoothstep(0.,.27,1.-u)
    signal_arm=-side*lerpf(from_z,to_z,smoothstep(0.,1.,u))/length

func planted(d):
    return state==IDLE or d==side or phase<=.1 or phase>=.9

func effective(bend):
    # Keep the hips flexed, allowing extra extension as the free leg passes.
    return bend*(1.-.36*weight)

func toe_angle(d):
    if state==IDLE:return 0.
    var fraction=0.
    if d==side:
        if state!=FINISH:fraction=smoothstep(.58,1.,phase)
    elif state!=START:
        fraction=1.-smoothstep(.1,.425,phase)
    return deg_to_rad(preload("res://toe_roll.gd").MAX_ANGLE)*fraction

func apply(a,bend):
    var r=a.rest
    var yspan=r.ThighL.y-r.FootL.y
    var unit=yspan/.848
    var bias=a.val("WeightShift")
    var bias_mix=bias*(1.-.77*weight)
    var sway=transfer*.035*unit+bias_mix*.038
    var yaw=-signal_arm*.067
    var roll=.034*transfer+.028*bias_mix
    var base=Quaternion(Vector3.UP,yaw)*Quaternion(Vector3.BACK,roll)
    var torso=Quaternion(Vector3.UP,-.66*yaw)*Quaternion(Vector3.BACK,-.38*roll)
    var pitch_spine=Quaternion(Vector3.RIGHT,.27*bend+a.val("Posture")*.13)
    var drop=unit*(weight*(.045-.032*pulse*pulse)+.008*absf(bias_mix))
    var upper_ref=Quaternion(Vector3.RIGHT,-.78*bend)
    var lower_ref=Quaternion(Vector3.RIGHT,.70*bend)
    var squat=r.FootL-r.ThighL-upper_ref*(r.ShinL-r.ThighL)-lower_ref*(r.FootL-r.ShinL)
    var root_shift=Vector3(sway,-drop+squat.y,squat.z)
    var centers=[]
    var goals=[]
    var angles=[]
    for d in [1,-1]:
        var suffix="L" if d==1 else "R"
        var hip=r.Root+base*(r["Thigh"+suffix]-r.Root)
        var target=r["Foot"+suffix]+Vector3(0,0,station-travel)
        if d!=side:target+=Vector3(0,swing_y*maxf(unit,.82),swing_z)
        var angle=toe_angle(d) if r.has("Toe1"+suffix) else 0.
        if angle>0.:
            var shift=a.toes.offset(a,d,suffix,angle)
            target+=Quaternion(Vector3.RIGHT,pitch if d!=side else 0.)*shift
        angles.append(angle)
        centers.append(hip)
        goals.append(target)
        # Both legs constrain the height of the same pelvis.
        var reach=r["Thigh"+suffix].distance_to(r["Shin"+suffix])+r["Foot"+suffix].distance_to(r["Shin"+suffix])
        var delta=target-hip-root_shift
        # Smooth the extension limit as support moves to the opposite foot.
        var limit=reach-.005*weight*unit
        var available=sqrt(maxf(0.,limit*limit-delta.x*delta.x-delta.z*delta.z))
        var ceiling=target.y+available-hip.y
        var softness=.011*weight*unit
        var correction=maxf(0.,softness-absf(ceiling-root_shift.y))
        root_shift.y=minf(root_shift.y,ceiling)-correction*correction/(4.*maxf(softness,.00001))
    a.translate_joint("Root",root_shift)
    a.rig.set_bone_pose_rotation(a.rig.find_bone("Root"),base)
    a.rig.set_bone_pose_rotation(a.rig.find_bone("Spine"),base.inverse()*torso*pitch_spine)
    for j in 2:
        var d=1 if j==0 else -1
        var suffix="L" if d==1 else "R"
        var thigh="Thigh"+suffix
        var shin="Shin"+suffix
        var ankle="Foot"+suffix
        var hip=centers[j]+root_shift
        var goal=goals[j]
        var upper=r[shin]-r[thigh]
        var lower=r[ankle]-r[shin]
        var span=goal-hip
        var line=span.normalized()
        var axis=(r[ankle]-r[thigh]).normalized()
        var pole=upper.slide(axis).normalized()
        # Bring the resting knee plane along with the leg; let the
        # kneecap face forward as flexion increases.
        var along=(upper.length_squared()-lower.length_squared()+span.length_squared())/(2.*span.length())
        var offset=sqrt(maxf(0.,upper.length_squared()-along*along))
        # Avoid multiplying the small resting inward bow during flexion.
        # Let the patella track toward the second toe.
        var bow=upper.slide(axis).length()
        var flex=clampf((offset-bow)/maxf(.001,unit*.11),0.,1.)
        var forward=Vector3(.14*d,0,1).normalized()
        var normal=pole.lerp(forward,1.-pow(1.-flex,2.)).slide(line).normalized()
        if bend>0.:
            var axis_bent=(upper_ref*upper+lower_ref*lower).normalized()
            var plane=(upper_ref*upper).slide(axis_bent).normalized()
            normal=normal.lerp(plane,smoothstep(0.,.7,bend)).slide(line).normalized()
        var knee=hip+line*along+normal*offset
        var first=Quaternion((upper_ref*upper).normalized(),(knee-hip).normalized())*upper_ref
        var second=Quaternion((lower_ref*lower).normalized(),(goal-knee).normalized())*lower_ref
        var sole=Quaternion(Vector3.RIGHT,pitch if d!=side else 0.)
        if angles[j]>0.:
            sole=sole*Quaternion(a.toes.axis(a,d),angles[j])
            a.toes.joints(a,suffix,d,angles[j])
            a.toes.peak[j]=angles[j]
        a.rig.set_bone_pose_rotation(a.rig.find_bone(thigh),base.inverse()*first)
        a.rig.set_bone_pose_rotation(a.rig.find_bone(shin),first.inverse()*second)
        a.rig.set_bone_pose_rotation(a.rig.find_bone(ankle),second.inverse()*sole)
