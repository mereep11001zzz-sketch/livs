"""BF8. Paired ulnar footprints and free walls on the posed surfaces.
Run through Blender for BVH. Lengths in mm. Inputs are in metres.
"""
import sys,csv,json
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import arrays,tree,events
if not __debug__:raise RuntimeError('assertions required')
def frames(src):
    def array(kind='f'):
        return np.frombuffer(stream.read(int.from_bytes(stream.read(4),'little')),'<'+kind).reshape(-1,3)
    with src.open('rb') as stream:
        for k in range(11):
            bone,flex=array('i'),array('i')
            for i in range(134):
                b,q,rot=array(),array(),array()
                assert b.shape==(544,3) and q.shape==(912,3) and rot.shape==(6,3)
                yield k,i,b,bone,q,flex,rot
        assert not stream.read(1)


def cross(x):
    return np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])

def component(t,lo,hi):
    return t[(t.min(1)>=lo)&(t.max(1)<hi)]-lo

def closed(t):
    edges=Counter((a,b) for tri in t for a,b in zip(tri,np.roll(tri,1)))
    assert all(n==edges[b,a]==1 for (a,b),n in edges.items())

def face_metrics(b,bt,x,t,first,u,v,origin):
    facets=[[j+17,j+1,j] if side==0 else [j+16,j+17,j] for j in range(first,first+3) for side in range(2)]
    # Match the exact supporting triangular faces and their winding.
    assert np.array_equal(bt[np.isin(bt,np.array(facets)).all(1)],facets)
    cap=t[t.max(1)<16] if origin else t[t.min(1)>=len(x)-16]
    assert len(cap)==14
    near=x[cap]
    area=cross(near)
    size=np.linalg.norm(area,axis=1)
    patch=b[facets].astype('d')*1000.
    length=0.
    normal=[]
    # Rows in cap order correspond to successive clips of carriers
    # 4..6 in reverse order. Share only the boundary between cells.
    for indices,j in [([0,1,2],4),([3,4],5),([5,6],2),([7,8],3),([9,10],0),([11,12,13],1)]:
        a,l,r=patch[j]
        basis=np.stack([l-a,r-a])
        uv=(near[indices]-a)@np.linalg.pinv(basis)
        dist=np.linalg.norm(uv@basis+a-near[indices],axis=-1)
        length=max(length,dist.max())
        assert uv.min()>-.001 and uv.sum(2).max()<1.001
        n=cross(patch[j:j+1])[0]
        normal.extend((area[indices]@n/np.linalg.norm(n)/size[indices]).tolist())
    # Independent reconstruction by material coordinates.
    anchors=[]
    for w in [v,u]:
        row=[]
        for j in range(first,first+3):
            row.extend([b[j]*(1-w)+b[j+16]*w,b[j]*(1-w)+b[j+17]*w])
        row.append(b[first+3]*(1-w)+b[first+19]*w)
        anchors.append(np.array(row,dtype='d')*1000.)
    distal,proximal=anchors
    expected=np.vstack([(distal[-1]+proximal[-1])/2,distal[::-1],(distal[0]+proximal[0])/2,proximal])
    tip=x[(-np.arange(16))%16] if origin else x[-16:]
    drift=np.linalg.norm(tip-expected,axis=1).max()
    return [drift,length,max(normal),size.sum()/2]

def inspect(b,bt,q,mt):
    dual='--origins' in sys.argv
    humerus=tree(b,bt[bt[:,0]<208])
    radius=tree(b,bt[bt[:,0]>=368])
    ulna=tree(b,bt[(bt[:,0]>=208)&(bt[:,0]<368)])
    biceps=tree(q,mt[mt.max(1)<480])
    reports=[]
    groups=[]
    for lo,hi,u,v in [(480,720,.61,.94),(720,912,.08,.43)]:
        x=q[lo:hi].astype('d')*1000.
        t=component(mt,lo,hi)
        distal=face_metrics(b,bt,x,t,244,u,v,False)
        if dual:
            proximal=face_metrics(b,bt,x,t,*((98,.015,.235) if lo==480 else (99,.34,.55)),True)
        body=tree(q[lo:hi],t)
        groups.append(body)
        # Retract only the terminal boundary by 0.1% of the last
        # segment. Leave its adjacent side triangles in the test.
        trimmed=q[lo:hi].copy()
        trimmed[-16:]+=.001*(trimmed[-32:-16]-trimmed[-16:])
        wall=tree(trimmed,t[t.min(1)<len(x)-16])
        if dual:
            trimmed=q[lo:hi].copy()
            trimmed[:16]+=.001*(trimmed[16:32]-trimmed[:16])
            proximal_wall=tree(trimmed,t[t.max(1)>=16])
        else:proximal_wall=body
        hits=[len(proximal_wall.overlap(humerus))+len(body.overlap(radius)),len(body.overlap(biceps))]
        hits.append(len(wall.overlap(ulna)))
        hits.append(sum(a<j and not set(t[a]).intersection(t[j]) for a,j in body.overlap(body)))
        volume=-np.sum(cross(x[t])*(x[t][:,0]-x.mean(0)))/6000.
        assert volume>0
        reports.extend([*hits,*distal,volume])
        if dual:reports.extend(proximal)
    return [len(groups[0].overlap(groups[1])),*reports]

def grid(src):
    for s in 'MF':
        for k,i,b,t,q,f,r in frames(src/(s+'.sample')):
            if i==0:
                for a,j in [(480,720),(720,912)]:closed(component(f,a,j))
                assert np.array_equal(t[(t.min(1)>=244)&(t.max(1)<=263)&(t.min(1)%16>=4)&(t.max(1)%16<=7)],np.array([[j+17,j+1,j] if side==0 else [j+16,j+17,j] for j in range(244,247) for side in range(2)]))
            yield [s,k,i,'grid'],inspect(b,t,q,f)

def win(src):
    for row in events(src):
        info=row.get('flexor',{})
        if 'hash' not in info:continue
        _,(_,bt,b,_),(ids,t,x,d),_=arrays(src/('%04d.flex'%row['n']),info['hash'])
        sel=((ids>=ids[0]+240)&(ids<ids[0]+960))|(ids>=ids[-1]-191)
        assert sel.sum()==912
        index=np.cumsum(sel)-1
        f=index[t[sel[t].all(1)]]
        for mode,m in [('run',x),('off',x-d)]:
            yield [row['stage'],row['n'],info['hash'],mode],inspect(b,bt,m[sel],f)

if __name__=='__main__':
    task,src,dst=sys.argv[-3:]
    with open(dst,'w',newline='') as fp:
        w=csv.writer(fp)
        extra=' origin_mm origin_plane origin_cos origin_area' if '--origins' in sys.argv else ''
        w.writerow((['rig','profile','frame'] if task=='grid' else ['stage','n','hash'])+['mode','pair']+[h+'_'+n for h in ['super','deep'] for n in ('bone biceps ulna_wall self drift_mm plane_mm cos area_mm2 ml'+extra).split()])
        for tag,values in {'grid':grid,'win':win}[task](Path(src)):
            w.writerow(tag+[round(float(x),7) for x in values])
