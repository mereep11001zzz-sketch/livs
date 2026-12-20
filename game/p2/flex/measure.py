"""Compare both knees in local material coordinates, including the hidden side."""
import sys,hashlib,csv,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'knee'))
from previous import Knee

def normal(v,faces):
 x,y,z=v[faces].transpose(1,0,2)
 return np.cross(y-x,z-x)

def region(v,t,pivot):
 p=v[t].mean(1)-pivot
 zone=(abs(p[:,0])<=36)&(abs(p[:,1])<=62)&(abs(p[:,2])>=18)
 front=t[zone&(p[:,2]>=0)]
 back=t[zone&(p[:,2]<0)]
 patch=t[np.linalg.norm(p,axis=1)<95]
 pairs={}
 edges=[]
 for j,(a,b,c)in enumerate(patch):
  for x,y in ((a,b),(b,c),(c,a)):
   if (y,x) in pairs:edges.append((pairs[y,x],j))
   pairs[x,y]=j
 def section(f):return f,np.linalg.norm(normal(v,f),axis=1).sum()
 return section(front),section(back),patch,np.array(edges).T

def reconstruct(b,lod):
 ids,t=b.skin[lod]
 v,_,fields,idx,w=b.layers[lod]
 changes=[]
 for name in ['Squat','FlexL','FoldL','FlexR','FoldR']:
  offset=np.zeros_like(v)
  if name in fields:
   p,d=fields[name]
   offset[p]=d
  changes.append(offset[ids])
 return np.array(changes),idx[ids],w[ids],t

def measure(stage,log,archive,dest):
 events=[e for e in map(json.loads,log.read_bytes().splitlines()) if e['event']=='frame']
 people={s:Knee(stage,s)for s in 'MF'}
 atlas={s+str(lod):reconstruct(b,lod)for s,b in people.items()for lod in [0,1]}
 def key(e):return e['subject'],json.dumps(e['options'],sort_keys=True)
 with np.load(archive,allow_pickle=False)as ar,dest.open('w',newline='')as f:
  def poses(event):
   buf=ar[event['surface_sha256']].tobytes()
   assert hashlib.sha256(buf).hexdigest()==event['surface_sha256']
   for e in event['knees']:
    b=people[e['subject'][0]]
    n=12*(e['count']+4*e['bodies'])
    v,m=b.decode(buf[:n],e['count'])
    yield b,e,v,np.array(list(m.values()))
    buf=buf[n:]
   assert len(buf)==0
  refs={}
  for event in events:
   if event['stage'] not in ('rest-skin','near-stand','far-stand'):continue
   for b,e,v,m in poses(event):
    if key(e)in refs or max(abs(e[s][0])for s in ('left','right'))>.01:continue
    t=atlas[e['subject']][3]
    bind=b.rest(e['options'])
    refs[key(e)]=v,{s:region(v,t,bind['Shin'+s])for s in 'LR'}
  rows=csv.writer(f)
  rows.writerow('n subject side stage visible angle front back sharp over90 residual_mm panel_error'.split())
  for event in events:
   for body,e,v,tr in poses(event):
    ref,bands=refs[key(e)]
    deltas,ids,w,t=atlas[e['subject']]
    u=np.clip(np.radians([e[s][0]for s in ('left','right')])/1.48,0,1)
    weights=e.get('weights',[0.]*4)
    if 'weights'in e:assert np.max(abs(np.column_stack([u,4*u*(1-u)]).ravel()-weights))<1e-5
    local=ref+np.einsum('i,ijk->jk',[e['effective'],*weights],deltas)
    posed=np.einsum('ij,ijk->ik',np.column_stack([local,np.ones(len(v))]),(tr[ids]*w[:,:,None,None]).sum(1))
    error=np.linalg.norm(posed-v,axis=1).max()
    for s in 'LR':
     front,back,patch,(i,j)=bands[s]
     ratios=np.array([np.linalg.norm(normal(v,t),axis=1).sum()/area for t,area in [front,back]])
     n=normal(v,patch)
     n/=np.linalg.norm(n,axis=1)[:,None]
     angle=np.degrees(np.arccos(np.clip((n[i]*n[j]).sum(1),-1.,1.)))
     shown=event.get('show_leg')==s
     difference=np.max(abs(ratios-e['area'])) if shown else 0.
     rows.writerow([event['n'],e['subject'],s,e['stage'],int(shown),round(e['left' if s=='L' else 'right'][0],4),*ratios.round(6),round(angle.max(),4),int((angle>90).sum()),round(error,7),round(difference,7)])
if __name__=='__main__':measure(*map(Path,sys.argv[-4:]))
