import numpy as np,json
from pathlib import Path
import flow as f,solver as s
s.configure()
P=Path(__file__).parent
data={}
for p in sorted(P.glob('*-native-*.npz')):
    if p.name.startswith('w126-'):
        method,h,dt='donor',100,.03
    else: method,mode,h,dt=p.stem.split('-');h=int(h);dt=float(dt)
    if abs(dt-.06*h/200)>1e-9:continue
    z=np.load(p);data[(method,h)]=(z['initial'],z['final'])
def diff(U,V,h):
    z=h*(np.arange(U.shape[0])+.5)[:,None]
    a=f.diagnose(U,z);b=f.diagnose(V,z)
    def errs(x,y):
        return dict(l1=float(np.mean(abs(x-y))),rms=float(np.sqrt(np.mean((x-y)**2))))
    return {key:errs(a[key],b[key]) for key in ['M','W','T','p','v','l','u','w']}
res=[]
for h in [200,100,50]:
    if ('muscl',h) in data and ('donor',h) in data:
        res.append(dict(compare='MUSCL versus donor, final',h=h,errors=diff(data['muscl',h][1],data['donor',h][1],h)))
for method in ['muscl','donor']:
    for h in [200,100]:
        if (method,h) in data and (method,h//2) in data:
            a,b=data[method,h],data[method,h//2]
            def coarsen(u):return u.reshape(a[0].shape[0],2,a[0].shape[1],2,6).mean((1,3))
            res.append(dict(compare='native coarse versus restricted fine conserved state',method=method,h=h,initial=diff(a[0],coarsen(b[0]),h),final=diff(a[1],coarsen(b[1]),h)))
(P/'spatial-audit.json').write_text(json.dumps(res,indent=2)+'\n')
