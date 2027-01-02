import pathlib,json,numpy as np,hashlib
OUT=pathlib.Path(__file__).resolve().parent
P14=OUT.parents[1]/'parallel-r14/body'
LOCK15=[]
def lock14(name):
 p=P14/name
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 rec=next(x for x in json.load(open(P14.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert h==rec['sha256']==hashlib.sha256((P14.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK15.append(dict(path=str(p.relative_to(OUT.parents[1])),sha256=h,bytes=p.stat().st_size))
 return p
for name in ['run.py','tracked.py','scaled.py','normalized.py','continuous.py','continuous_fast.py','TRACK-SUMMARY.json','R14-CANDIDATES.json','R14-SCALED-480.json','R14-TRACKED.json','R14-CONTINUOUS-GEOMETRY.json']:
 lock14(name)
# Pass file identity explicitly, so nested R14 source compilation resolves its original folder.
__file__=str(P14/'normalized.py')
exec(compile(lock14('normalized.py').read_text().split('\nresults=[]\n')[0],__file__,'exec'))
__file__=str(OUT/'probe.py')
prior15={n:json.loads(lock14(f'R14-NORMALIZED-{n}.json').read_text()) for n in (120,240,480)}
print('platform',platform,'A',A,'b1',b1,'pa',pa,'p',p)
print('obstacles',obs)
from scipy.optimize import root
def cmcenter(hxz,y,feet):
 h=np.array([hxz[0],y,hxz[1]]);C,R,I,m,st=kin9(np.r_[h,feet]);return (m[:,None]*C).sum(0)[[0,2]]/sum(m)
feet=np.array(prior15[120]['endpoint'][3:]);feet[1]=pa['ankle']
for a in [.0,.25,.5,.75,1.]:
 dest=(1-a)*np.array([.55,.0725])+a*np.array([.762,-.0725])
 r=root(lambda x:cmcenter(x,.58,feet)-dest,[.51+a*.25,.09-a*.18]);q=np.r_[[r.x[0],.58,r.x[1]],feet];st=childstate(q[:3],[q[6:],q[3:6]],p,pa);print(a,r.success,q[:3],dest,[Q4.exact_space(st,o)[:3] for o in obs])
feet=np.array([.58,.04,-.23,.5,.07,.0725])
for a in [0,.25,.5,.75,1]:
 dest=(1-a)*np.array([.55,.0725])+a*np.array([.63,-.23])
 r=root(lambda x:cmcenter(x,.53,feet)-dest,[.51+a*.1,.09-a*.35]);q=np.r_[[r.x[0],.53,r.x[1]],feet];st=childstate(q[:3],[q[6:],q[3:6]],p,pa);print('side',a,r.success,q[:3],dest,[Q4.exact_space(st,o)[:3] for o in obs])
