"""Pose transfer stress test, lower leg against talus only, not a new playtest."""
import sys,csv,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from inspect_foot import parts,tree,sculpt,cases

def run(stage,folder,out,seed):
 frames=[e for e in map(json.loads,(folder/'foot-run.jsonl').read_bytes().splitlines()) if e['event']=='frame']
 poses={}
 with np.load(folder/'foot.npz',allow_pickle=False)as ar:
  for e in frames:
   if not e['stage'].startswith('near-'):continue
   data=np.frombuffer(ar[e['surface_sha256']],'<f').reshape(-1,3).astype(float)
   for i,s in enumerate('MF'):
    item=e['feet'][i];n=item['count']
    tr=data[n:n+16].reshape(4,4,3)
    data=data[n+16+item.get('internal',0):]
    for j,side in enumerate('LR'):
     inv=np.linalg.inv(tr[j,:3])
     m=tr[j+2,:3]@inv
     shift=1000*(tr[j+2,3]-tr[j,3])@inv
     poses.setdefault((s,side),[]).append((e['n'],m,shift))
 with out.open('w',newline='')as file:
  rows=csv.writer(file)
  rows.writerow(['sex','side','case','poses','crossed','max_pairs','peak_frame','min_vertex_gap'])
  for s in 'MF':
   meta,layers=parts(stage/(s+'.bin'))
   _,t,_,ix,w=layers[2]
   for side in 'LR':
    mask=ix[:,0]==[b[0] for b in meta['bones']].index('Shin'+side)
    tri=t[mask[t].all(1)]
    _,_,lo,hi=next(x for x in meta['foot_paths']['Structure']if x[:2]==['Talus',side])
    faces=t[(t[:,0]>=lo)&(t[:,0]<hi)]-lo
    for label,opt in [*cases(),*cases(seed)]:
     co=sculpt(layers[2],opt)
     dome=tree(co[lo:hi],faces)
     # Only distal rings can approach the foot in the sampled poses.
     sh=tri[co[tri,1].min(1)<165]
     vs,inverse=np.unique(sh.ravel(),return_inverse=True)
     best=1e9;cross=peak=0;when=''
     for n,m,shift in poses[s,side]:
      q=co[vs]@m+shift
      count=len(dome.overlap(tree(q,inverse.reshape(-1,3))))
      if count:cross+=1
      if count>peak:peak=count;when=n
      best=min(best,min(dome.find_nearest(pt)[3] for pt in q))
     rows.writerow([s,side,label,len(poses[s,side]),cross,peak,when,round(best,4)])
if __name__=='__main__':run(*map(Path,sys.argv[-4:-1]),sys.argv[-1])
