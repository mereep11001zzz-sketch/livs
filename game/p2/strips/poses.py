"""Check co-oriented adjacent triangles of each individual hair strip in reconstructed poses."""
from pathlib import Path
import sys,csv
import numpy as np

def read(f,t='f',n=3):
 size=int.from_bytes(f.read(4),'little')
 return np.frombuffer(f.read(size),'<'+t).reshape(-1,n)
def mesh(f):
 tri=read(f,'i')
 return read(f),tri.tolist()
def groom(path):
 with path.open('rb') as f:
  v,tri=mesh(f)
  deltas=[read(f)-v for _ in range(int.from_bytes(f.read(4),'little'))]
  p,cap=mesh(f)
  assert not f.read(1)
 return v,tri,deltas,p,cap

def analysis(folder,tag):
    styles=[]
    count=416 if tag.endswith('1') else 720
    for i in range(1,4):
        v,tri,d,p,c=groom(folder/(tag+str(i)+'.hair'))
        t=np.array(tri).reshape(count,-1,3)
        assert np.all((np.diff(t[:,:,0],axis=1)==0)|(np.diff(t[:,:,0],axis=1)==2))
        styles.append((v,t,d))
    counts=[len(item[2]) for item in styles]
    assert counts in ([5,5,5],[5,7,5])
    for profile in [-1,0,1]:
        with (folder/(tag+'_'+str(profile)+'.skin')).open('rb') as stream:
            read(stream,'i')
            while stream.peek(1):
                meta=read(stream,n=1).ravel()
                read(stream)
                for i,(v,t,d) in enumerate(styles,1):
                    points=v.copy()
                    assert len(meta)==17+max(counts)
                    for weight,delta in zip(meta[17:17+len(d)],d):
                        if weight:points+=weight*delta
                    # A rigid change of frame keeps normal angles invariant.
                    x=points[t].astype(np.float64)
                    n=np.cross(x[:,:,1]-x[:,:,0],x[:,:,2]-x[:,:,0])
                    size=np.linalg.norm(n,axis=2,keepdims=True)
                    assert size.min()>0
                    n/=size
                    cosines=(n[:,1:]*n[:,:-1]).sum(axis=2)
                    j,k=np.unravel_index(cosines.argmin(),cosines.shape)
                    yield [tag,i,profile,int(meta[0]),int((cosines<0).sum()),round(np.rad2deg(np.arccos(cosines[j,k])),4),j,k]
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow('rig_lod,style,profile,frame,folds_over_90,max_deg,strip,triangle'.split(','))
for tag in ('M0','M1','F0','F1'):
    w.writerows(analysis(Path(sys.argv[1]),tag))
