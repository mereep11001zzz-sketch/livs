"""Recompute every recorded hand and foot surface in a separate process.
Use with Blender 4.4 and a verified bake. Archive only distinct captures."""
import csv,sys,hashlib,json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'thorax'),str(root/'extremities')]
from layers import parts
from inspect_mesh import overlap
def inside_block(v,t):
 # Test every triangle against the interior, including the region outside the digit mask.
 half=np.array([16.,18.,42.5])-.05
 a=v[t]
 candidates=a[((a.min(1)<half)&(a.max(1)>-half)).all(1)]
 count=0
 for tri in candidates:
  poly=list(tri)
  for axis in range(3):
   for sign in (1,-1):
    new=[]
    for i,x in enumerate(poly):
     prev=poly[i-1]
     d1=x[axis]*sign-half[axis]
     d0=prev[axis]*sign-half[axis]
     if (d0<0)!=(d1<0):new.append(prev+(x-prev)*d0/(d0-d1))
     if d1<0:new.append(x)
    poly=new
  count+=int(bool(poly))
 return count

def topology(baked):
 for s in (('MX','FX') if '--forearm' in sys.argv else ('M','F')):
  m,l=parts(baked/(s+'.bin'))
  y=next(p[2][1] for p in m['bones'] if p[0]=='HandL')*1000
  for j,(v,t,_,_,_) in enumerate(l[:2]):
   foot=v[:,1]<150
   hand=(abs(v[:,0])>217)&(v[:,1]<y+57)&~foot
   ids=np.flatnonzero(foot|hand)
   remap=np.full(len(v),-1,int)
   remap[ids]=np.arange(len(ids))
   groups=[remap[t[mask[t].all(1)]] for mask in (foot,hand)]
   yield s+str(j),(ids,foot[ids],groups)

def main():
 baked,folder,out=map(Path,sys.argv[-3:])
 if folder.is_dir():
  log=folder/'run.jsonl'
  archive=None
 else:
  log=folder.parent/'extremities-run.jsonl'
  archive=np.load(folder)
 info=dict(topology(baked))
 retained={}
 with out.open('w',newline='') as f:
  rows=csv.writer(f)
  rows.writerow('frame stage actor foot_pairs hand_pairs inside foot_y_mm witness_a witness_b'.split())
  for r in map(json.loads,log.read_bytes().splitlines()):
   if r['event']!='frame':continue
   h=r['surface_sha256']
   data=(folder/f"{r['n']:04d}.surface").read_bytes() if archive is None else archive[h].tobytes()
   assert hashlib.sha256(data).hexdigest()==h
   if archive is None:retained[h]=np.frombuffer(data,'u1')
   cursor=0
   for model in r['models']:
    if not model['visible']:continue
    tag=model['sex']+str(model['lod'])
    ids,feet,groups=info[tag]
    assert len(ids)==model['distal']
    p=np.frombuffer(data,'<f',count=len(ids)*3,offset=cursor).reshape(-1,3).astype(float)*1000
    cursor+=len(ids)*12
    pairs=[overlap(p,t.tolist()) for t in groups]
    witness=['','']
    for tri,hits in zip(groups,pairs):
     if hits:witness=['/'.join(map(str,ids[tri[k]])) for k in hits[0]]
    inside=inside_block(p-np.array(r['piece'])*1000,groups[1]) if r['grip'] else 0
    bottom=round(p[feet,1].min(),5)
    rows.writerow([r['n'],r['stage'],tag,len(pairs[0]),len(pairs[1]),inside,bottom,*witness])
   assert cursor==len(data)
 if archive is None and '--pack' in sys.argv:
  np.savez_compressed(out.parent/'poses.npz',**retained)
 print('wrote',out.name)

if __name__=='__main__':main()
