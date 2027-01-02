import pathlib,json,hashlib,importlib.util,numpy as np
O20=pathlib.Path(__file__).resolve().parent;P19=O20.parents[1]/'parallel-r19/body';LOCK20=[]
def lock19(name):
 f=P19/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P19.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P19.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK20.append(dict(path=str(f.relative_to(O20.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver_v2.py','audit.py','R19-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock19(x)
spec=importlib.util.spec_from_file_location('locked_r19_model',P19/'model.py');M19=importlib.util.module_from_spec(spec);spec.loader.exec_module(M19)
for k in dir(M19):
 if not k.startswith('_') and k not in ('O20','P19','LOCK20','lock19','M19'):globals()[k]=getattr(M19,k)
END19={n:json.load(open(lock19(f'R19-gentle-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END19.values())
def palm_target(q,center,theta):
 wrist=np.asarray(center)-rz(theta)@HAND_OFF
 z=q.copy();z[9:11]=arm_ik(q[:13],0,wrist+HAND_OFF);z[13]=theta;return z
def edge_local(theta):
 return np.flatnonzero(LOW[:,0]*np.sin(theta)<0).tolist()
def edge_target(q,theta,x,height):
 c=palm(q)[0];z=c[2];h=.7+HAND_HALF[0]*abs(np.sin(theta))+HAND_HALF[1]*np.cos(theta)+height
 return palm_target(q,[x,h,z],theta)
