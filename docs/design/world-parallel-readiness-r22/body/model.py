import pathlib,json,hashlib,importlib.util,numpy as np
O22=pathlib.Path(__file__).resolve().parent;P21=O22.parents[1]/'parallel-r21/body';LOCK22=[]
def lock21(name):
 f=P21/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P21.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P21.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK22.append(dict(path=str(f.relative_to(O22.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver_robust.py','audit.py','R21-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock21(x)
spec=importlib.util.spec_from_file_location('locked_r21_model',P21/'model.py');M21=importlib.util.module_from_spec(spec);spec.loader.exec_module(M21)
for k in dir(M21):
 if not k.startswith('_') and k not in ('O22','P21','LOCK22','lock21','M21'):globals()[k]=getattr(M21,k)
END21={n:json.load(open(lock21(f'R21-{"robust" if n==240 else "corner"}-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END21.values())
THETA=-.22;ROLL=.20
def point_pose(q,point,gap,theta=THETA,roll=ROLL):
 R=rz(theta)@rx(roll);corn=LOW@R.T;j=int(np.argmin(corn[:,1]));center=np.array(point)-corn[j]+np.array([0,gap,0]);wrist=center-R@HAND_OFF
 z=q.copy();z[2]=wrist[2]-SHOULDER[2];sh=z[:3]+SHOULDER;d=float(np.linalg.norm(wrist-sh));angles=arm_ik(z[:13],0,wrist+HAND_OFF)
 detail=dict(target_point_m=list(point),gap_m=gap,required_hip_z_m=float(z[2]),wrist_shoulder_distance_m=d,reach_limit_m=float(sum(ARM_L)),reachable=angles is not None,corner=j)
 if angles is None:return None,detail
 z[9:11]=angles;z[13:]=[theta,roll]
 detail['actual_target_corner_m']=palm15(z)[3][j].tolist()
 detail['target_alignment_error_m']=float(np.max(abs(palm15(z)[3][j]-np.array(point)-[0,gap,0])))
 return z,detail
