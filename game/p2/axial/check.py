"""Replay axial checks on raw Godot samples. Open the corresponding authoring file.
The query uses the same vertex ranges in each generation."""
from pathlib import Path
import sys,bpy,numpy as np,json,csv,hashlib
from collections import Counter
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thigh'))
from intersections import topo,load,surface

def inside(skin,p):
 # Parity in three oblique directions. This is only an additional probe
 # for disconnected pieces which are wholly outside a closed surface.
 votes=0
 for d in ((.07,.18,.98),(.09,-.17,-.98),(-.18,.06,.98)):
  v=Vector(d).normalized()
  q=Vector(p)
  n=0
  for _ in range(50):
   hit=skin.ray_cast(q,v)[0]
   if hit is None:break
   q=hit+v*.00001
   n+=1
  votes+=n%2
 return votes>=2

def inspect(folder,output):
 cache={}
 with output.open('w',newline='') as f:
  writer=csv.writer(f)
  writer.writerow('sample rig profile step hits outside head other skin_sha256 sample_sha256 parts'.split())
  for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
   tag=row['rig']
   if tag not in cache:
    o=bpy.data.objects['Structure'+tag[0]]
    prior='axial' not in o
    if prior:
     regions={'NeckBar':[1946,2016],'Sternum':[6286,6356],'ShoulderL':[14994,15148],'ShoulderR':[16814,16968]}
     for i in range(24):regions['OldColumn'+str(i)]=[2016+175*i,2191+175*i]
     for i in range(11):regions['Loop'+str(i)]=[6356+756*i,7112+756*i]
    else:regions=json.loads(o['axial'])
    label=np.full(len(o.data.vertices),'other',dtype='U24')
    label[:1946]='head'
    for name,(lo,hi) in regions.items():label[lo:hi]=name
    sk,bone=topo(folder,tag)[:2]
    assert (label[bone]==label[bone[:,0],None]).all()
    cache[tag]=sk,bone,label[bone[:,0]],regions
   sk,bone,label,regions=cache[tag]
   stem=row['stem']
   digest=hashlib.sha256((folder/(stem+'.sample')).read_bytes()).hexdigest()
   assert digest==row['digest']
   _,ps=load(folder,stem)
   a,b=ps[:2]
   skin=surface(a,sk)
   hits=skin.overlap(surface(b,bone))
   counts=Counter(label[j] for i,j in hits)
   head=counts.pop('head',0)
   other=counts.pop('other',0)
   # Probe a vertex per component, including mutually disconnected
   # segments of ribs, transverse processes and scapular ridges.
   outside=[]
   for name,(lo,hi) in regions.items():
    if name in counts and not name.startswith(('Rib','Loop')):continue
    if hi-lo==175:indices=[lo,lo+70,lo+119]
    elif hi-lo==154:indices=[lo,lo+84]
    elif name.startswith(('Rib','Loop')):indices=range(lo,hi,42)
    else:indices=[lo]
    if any(not inside(skin,b[i]) for i in indices):outside.append(name)
   sha=hashlib.sha256(a.tobytes()+sk.tobytes()).hexdigest()
   writer.writerow([stem,tag,row['profile'],row['step'],sum(counts.values()),len(outside),head,other,sha,digest,
                    ' '.join(k+'='+str(n) for k,n in sorted(counts.items()))+'/'+' '.join(outside)])
if __name__=='__main__':inspect(*map(Path,sys.argv[sys.argv.index('--')+1:]))
