"""BVH and contact tests on captured Godot positions, in model space."""
from pathlib import Path
from collections import Counter
import bpy,numpy as np,json,hashlib,sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thigh'))
from intersections import topo,load,surface
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'axial'))
from check import inside
from mathutils import Vector

def parts(o):
 names=np.full(len(o.data.vertices),'other',dtype='U24')
 for name,(a,b) in json.loads(o['axial']).items():names[a:b]=name
 if 'skull' in o:
  desc=json.loads(o['skull'])
  for name,(a,b) in desc['parts'].items():
   ix=np.arange(a,b)
   names[ix+(ix>=1946)*desc['offset']]=name
 else:
  names[:168]='Vault'
  names[168:280]='OldJaw'
  names[280:350]='Nasal'
  for side,start in [('R',350),('L',1148)]:
   names[start:start+588]='Orbit'+side
   names[start+588:start+658]='Cheek'+side
   names[start+658:start+728]='Arch'+side
   names[start+728:start+798]='Maxilla'+side
 return names

def inspect(folder,dst):
 cache={}
 with dst.open('w',newline='') as out:
  w=csv.writer(out)
  w.writerow('sample rig profile step skin_pairs outside head_c1 jaw_skull dens_c1 left_mm right_mm left_area right_area jaw_left_mm jaw_right_mm skin_fold sample_sha256 parts'.split())
  for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
   tag=row['rig']
   if tag not in cache:
    o=bpy.data.objects['Structure'+tag[0]]
    names=parts(o)
    sk,t=topo(folder,tag)[:2]
    label=names[t[:,0]]
    assert (names[t]==label[:,None]).all()
    atlas=np.isin(label,['C1','FacetL','FacetR'])
    jaw=np.isin(label,['MandibleL','MandibleR','HingeL','HingeR'])
    head=(t[:,0]<1946)|((t[:,0]>=len(names)-json.loads(o['skull'])['count']+1946) if 'skull' in o else False)
    head&=~(atlas|jaw)
    inspectable=np.isin(label,['C1','C2','C3','C4','C5','C6','C7','Dens'])|head|atlas|jaw
    vertices={k:np.flatnonzero(names==k) for k in set(label[inspectable])}
    cache[tag]=sk,t,label,head,atlas,jaw,vertices
   sk,t,label,head,atlas,jaw,vertices=cache[tag]
   key=row['stem']
   digest=hashlib.sha256((folder/(key+'.sample')).read_bytes()).hexdigest()
   assert digest==row['digest']
   _,ps=load(folder,key)
   p,b=ps[:2]
   skin=surface(p,sk)
   contacts=skin.overlap(surface(b,t))
   counts=Counter(label[j] for i,j in contacts)
   outside=[k for k,ix in vertices.items() if k not in counts and not inside(skin,b[ix[len(ix)//2]])]
   skull=surface(b,t[head])
   ring=surface(b,t[atlas])
   overlap=len(skull.overlap(ring))
   mandible=len(skull.overlap(surface(b,t[jaw]))) if jaw.any() else -1
   dens=len(ring.overlap(surface(b,t[label=='Dens'])))
   gap=[];area=[];joint=[]
   for side in 'LR':
    if not jaw.any():
     gap.append(min(skull.find_nearest(b[i].tolist())[3]*1000 for i in vertices['C1']))
     area.append(0)
     joint.append(-1)
     continue
    patch=surface(b,t[label=='Facet'+side])
    cap=vertices['Condyle'+side][:14]
    gap.append(min(patch.find_nearest(b[i].tolist())[3]*1000 for i in cap))
    # Sum projected triangle areas whose centroids hit the articular
    # surface. Rays follow the local inferior direction.
    a=b[cap].astype(float)
    center=a.mean(0)
    normal=np.cross(a[0]-center,a[1]-center)
    normal/=np.linalg.norm(normal)
    total=0.
    for u,v in zip(a,np.roll(a,-1,axis=0)):
     ray=patch.ray_cast(((u+v+center)/3).tolist(),(-normal).tolist(),.002)
     if ray[0] is not None:total+=np.linalg.norm(np.cross(u-center,v-center))*.5e6
    area.append(total)
    joint.append(min(skull.find_nearest(b[i].tolist())[3]*1000 for i in vertices['Hinge'+side]))
   # All non-adjacent skin crossings near the head, including inner mucosa.
   ids=np.where(p[sk].mean(1)[:,1] > b[vertices['C5'],1].mean())[0]
   patch=surface(p,sk[ids])
   self_hits=sum(1 for i,j in patch.overlap(patch) if i<j and not set(sk[ids[i]])&set(sk[ids[j]]))
   w.writerow([key,tag,row['profile'],row['step'],len(contacts),len(outside),overlap,mandible,dens,
              *[round(x,6) for x in gap+area+joint],self_hits,digest,' '.join(k+'='+str(v) for k,v in sorted(counts.items()))+'/'+' '.join(sorted(outside))])
if __name__=='__main__':inspect(*map(Path,sys.argv[sys.argv.index('--')+1:]))
