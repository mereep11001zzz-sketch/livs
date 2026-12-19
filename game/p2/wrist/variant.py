"""Create the angle-sweep variant in an isolated copy of the staged project."""
import sys,shutil
from pathlib import Path
origin,dest=map(Path,sys.argv[-2:])
assert origin.resolve()!=dest.resolve() and not dest.exists()
shutil.copytree(origin,dest,ignore=shutil.ignore_patterns('.godot','*.uid','*.import'))
p=dest/'actor.gd'
s=p.read_text(encoding='utf8')
s=s[:s.index("func reach(wrist")]+'''func reach(wrist,amount):
    var a=pivot("ArmL").origin
    var axis=(wrist-a).normalized()
    var b=rest.ArmL.distance_to(rest.ForeL)
    var c=rest.ForeL.distance_to(rest.HandL)
    var dist=clampf(wrist.distance_to(a),abs(b-c)+.001,b+c-.001)
    var u=(b*b+dist*dist-c*c)/(2*dist)
    var q=pinch_rotations(0)[0]
    # The hand direction sets a pole on the circle of reachable elbow positions.
    var palm=q*((rest.Digit2L-rest.HandL)*hand_scale()).normalized()
    var pole=(-palm).lerp(Vector3(1,-.35,-.48),.14)
    var elbow=a+axis*u+pole.slide(axis).normalized()*sqrt(maxf(0,b*b-u*u))
    var before=pivot("HandL").origin
    aim("ArmL","ForeL",pivot("ForeL").origin.lerp(elbow,amount))
    aim("ForeL","HandL",before.lerp(wrist,amount))
    # Rotate about the forearm's own long axis. Do not add this twist to
    # the final world-space finger orientation or change the reach length.
    var target=pivot("ForeL").basis.get_rotation_quaternion().inverse()*q
    var axis_local=(rest.HandL-rest.ForeL).normalized()
    var rotation=2.*atan2(Vector3(target.x,target.y,target.z).dot(axis_local),target.w)
    rotation=wrapf(rotation,-PI,PI)
    var twist=Quaternion(axis_local,clampf(rotation*.95,-1.50,1.50)*amount)
    if sex!="Growth":rig.set_bone_pose_rotation(rig.find_bone("RollL"),twist)
    # Let the palm follow the distal forearm until close to the approach point.
    var align=amount*amount
    rig.set_bone_pose_rotation(rig.find_bone("HandL"),twist.slerp(target,align))
'''+s[s.index('func facial_pose'):]
s=s[:s.index("func pinch_rotations")]+'''var yaw=.0
var proximal=.0
var distal=.0
func pinch_rotations(opening):
    var u=pinch_pose
    var base=Quaternion(Vector3.UP,PI)*roll(u[0],u[1],u[2])
    var out=[Quaternion(Vector3.UP,yaw)*base,
        roll(u[3],u[4],u[5]-.13*opening),roll(0,u[6],0),
        roll(0,u[7],u[8]+.25*opening),roll(0,0,u[9])]
    var axis=base.inverse()*Vector3.UP
    for i in [1,3]:
        out[i+1]=Quaternion(out[i].inverse()*axis,-yaw*distal)*out[i+1]
        out[i]=Quaternion(axis,-yaw*proximal)*out[i]
    return out
'''+s[s.index('func palm_poses'):]
s=s.replace('reach(wrist,reaching,clearance)','reach(wrist,reaching)')
s=s[:s.index("func move_hand(prop")]+'''func move_hand(prop,t):
    # The grip target is in world space. Compare in actor space so a nonuniform
    # height scale does not turn an unreachable posture into a fake pinch.
    var span=rest.ArmL.distance_to(rest.ForeL)+rest.ForeL.distance_to(rest.HandL)
    var shoulder=pivot("ArmL").origin
    cannot_reach=(to_local(prop)+wrist_offset).distance_to(shoulder)>span-.001
    if cannot_reach:t=minf(t,.54)
    var m=smoothstep(.0,.54,t)
    var v=1-smoothstep(.54,.86,t)
    var wrist=to_local(prop)+wrist_offset+Vector3.UP*.10*v
    wrist.x+=.16*sin(m*PI)
    pose(0,0,0,0,smoothstep(.86,1,t),0,0,0,wrist,m)
'''
p.write_text(s,encoding='utf8')
