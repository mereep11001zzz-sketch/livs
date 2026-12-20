"""Count actual intersections with the rest of the skeleton, by owning bone."""
import bpy
import sys,csv,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thigh"))
from intersections import load,topo,surface

def inspect(folder,dest):
 cache={}
 with dest.open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow(["sample","stage","rig","frame","Head","Neck","Ribs","Spine","Root","Cervical","other","sha256"])
  for row in map(json.loads,(folder/'models.jsonl').read_bytes().splitlines()):
   if not row["profile"].endswith(('-base','-crouch','-walk')):continue
   tag=row['rig']
   if tag not in cache:
    o=bpy.data.objects['Structure'+tag[0]]
    label=[o.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name for v in o.data.vertices]
    sk,bone=topo(folder,tag)[:2]
    cache[tag]=sk,bone,[label[t[0]] for t in bone]
   sk,bone,labels=cache[tag]
   _,points=load(folder,row['stem'])
   hits=surface(points[0],sk).overlap(surface(points[1],bone))
   groups=Counter(labels[j] for i,j in hits)
   parts=[groups[n] for n in ('Head','Neck','Ribs','Spine','Root','Cervical')]
   out.writerow([row['stem'],row['profile'],tag,row['step'],*parts,len(hits)-sum(parts),row["digest"]])
if __name__=='__main__':inspect(*map(Path,sys.argv[sys.argv.index('--')+1:]))
