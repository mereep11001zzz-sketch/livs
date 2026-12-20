"""BF13. Compare paired outer skins at identical pose and size, including decimation."""
from pathlib import Path
import sys,csv,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import arrays
if not __debug__:raise RuntimeError('assertions required')

def read(src,win):
    if win:
        ids=json.loads((src/'flexor-stills.json').read_bytes())
        wanted={ids[k+'0-0-muscle'] for k in 'MF'}
    for r in map(json.loads,(src/('flexor-run.jsonl' if win else 'run.jsonl')).read_bytes().splitlines()):
        if not win or (r.get('event')=='frame' and r['n'] in wanted):
            z=r['flexor']
            data=arrays(src/('%04d.flex'%r['n']),z['hash'])
            yield r,data

def depth(v,t,frame):
    p,side,front,axis=frame
    u=(v-p)@axis
    a=t[(u[t].min(1)<=0)&(u[t].max(1)>0)]
    i,j=a.ravel(),np.roll(a,-1,axis=1).ravel()
    sel=(u[i]<=0)&(u[j]>0)|(u[i]>0)&(u[j]<=0)
    i,j=i[sel],j[sel]
    d=v[i]+(v[j]-v[i])*(u[i]/(u[i]-u[j]))[:,None]-p
    near=np.linalg.norm(d,axis=1)<.085
    return (d[near]@front).max()*1000

def normals(v,t):
    return np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])

def pair(old,new):
    (a,A),(b,B)=old,new
    assert (a['stage'],a['n'])==(b['stage'],b['n'])
    assert all(np.array_equal(x,y) for x,y in zip(A[1],B[1]))
    p,s,f,u=frame=np.array(b['flexor']['axis'])
    assert np.array_equal(np.array(a['flexor']['axis'])[1:],frame[1:])
    out=[b['stage'],a['n'],a['flexor']['hash'],b['flexor']['hash']]
    for index in (0,3):
        _,t,x,_=A[index]
        _,g,y,_=B[index]
        assert np.array_equal(t,g)
        diff=np.linalg.norm(y-x,axis=1)*1000
        moved=diff>.001
        distance=np.linalg.norm(x[moved]-p,axis=1)
        part=t[moved[t].any(1)]
        n=normals(x,part)
        m=normals(y,part)
        before,after=[np.linalg.norm(q,axis=1) for q in [n,m]]
        c=(n*m).sum(1)/(before*after)
        old_z,new_z=depth(x,t,frame),depth(y,t,frame)
        out.extend([moved.sum(),*map(lambda z:round(float(z),6),[diff.max(),distance.max()*1000,old_z,new_z,c.min(),(after/before).min(),(after/before).max()])])
    return out

if __name__=='__main__':
    left,right,dst=map(Path,sys.argv[-3:])
    win='--win' in sys.argv
    with dst.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('stage n old_hash new_hash'.split()+[k+col for k in ('skin_','support_') for col in 'moved peak_mm radius_mm before_mm after_mm cos area_min area_max'.split()])
        count=0
        for a,b in zip(read(left,win),read(right,win),strict=True):
            w.writerow(pair(a,b))
            count+=1
        assert count==(2 if win else 100)
