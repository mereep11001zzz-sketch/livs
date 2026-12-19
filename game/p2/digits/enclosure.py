"""Compare rigid finger bones with the measured skin in world coordinates."""
import sys,json,csv,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ['thorax','extremities']]
from layers import parts
from inspect_mesh import block

def hand_bones(m,bone):
 v,t,sh,idx,w=bone
 names=np.array([n for n,_,_ in m['bones']])
 mask=np.array([name.startswith(('Hand','Digit','Mcp','Tip','Dip')) for name in names])[idx[:,0]]
 nodes=np.flatnonzero(mask)
 assert len(nodes)==4220
 assert np.all(w[nodes,0]>.9999)
 lookup=np.full(len(v),-1);lookup[nodes]=np.arange(len(nodes))
 faces=lookup[t[mask[t].all(1)]]
 field={}
 for key,(ix,d) in sh.items():
  z=np.zeros_like(v)
  z[ix]=d
  if z[nodes].any():field[key]=z[nodes]
 return v[nodes],faces,field,idx[nodes,0],names

def solid(v,t):return BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
def posed(bind,fk,groups):
 q=fk[groups].astype(float)
 return np.einsum('ij,ijk->ik',bind,q[:,:3])+1000*q[:,3]

def test(verts,faces,b,t,seg,names):
 tree=solid(b,t)
 skin=solid(verts,faces)
 surface=tree.overlap(skin)
 inner=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(t[i]).intersection(t[j])]
 def part(i):return names[seg[t[i][0]]]
 return [len(surface),len(inner),'/'.join(sorted(set(part(i) for i,j in surface))),'/'.join(sorted(set(part(i)+'-'+part(j) for i,j in inner)))]

def check(stage,folder):
 rows=list(csv.DictReader((folder/'samples.csv').open()))
 inputs=json.loads((folder/'inputs.json').read_bytes())
 with (folder/'enclosure.csv').open('w',newline='') as out:
  write=csv.writer(out)
  write.writerow('actor case stage skin_pairs internal_pairs surface_bones internal_bones'.split())
  for a in 'MF':
   m,l=parts(stage/(a+'.bin'))
   v,bt,field,seg,names=hand_bones(m,l[2])
   bt=bt.tolist()
   for lod in '01':
    tag=a+lod
    actions=[r for r in rows if r['sex']+r['lod']==tag]
    fk=np.fromfile(folder/(tag+'.fk'),'<f').reshape(-1,len(names),4,3)
    assert len(fk)==len(actions)
    with (folder/(tag+'.samples')).open('rb') as f:
     ids=block(f,'<i');tri=block(f,'<i',3)
     skin=tri[(l[int(lod)][0][ids,1]>500)[tri].all(1)].tolist()
     for r,mats in zip(actions,fk):
      pos=block(f,'<f',3).astype(float)*1000.
      if r['stage'].startswith(('walk','squat')):continue
      bind=v.copy()
      for k,weight in inputs[r['case']].items():
       if k in field:bind+=weight*field[k]
      coords=posed(bind,mats,seg)
      write.writerow([tag,r['case'],r['stage'],*test(pos,skin,coords,bt,seg,names)])
     assert not f.read(1)
    print(tag,len(actions))
if __name__=='__main__':check(*map(Path,sys.argv[-2:]))
