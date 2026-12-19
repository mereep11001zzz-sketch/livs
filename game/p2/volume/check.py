"""Independent area, volume and face intersection tests on Godot output."""
from pathlib import Path
import csv,json,sys,struct,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from baseline import meshes,vol,boundary
src,path,dest=sys.argv[-3:]
regions=['DepotBelly','DepotArm','DepotThigh']
with open(src,'rb') as f,open(dest,'w',newline='') as file:
 out=csv.writer(file)
 out.writerow('model lod experiment fat belt arm biceps thigh abdomen belly_ml arm_ml thigh_ml error_ml residual_mm pairs first_pair peak_weight'.split())
 cache={}
 original={}
 base={}
 pivot={}
 def get(tag,lod):
  if (tag,lod) in cache:return cache[tag,lod]
  for idx,v,t,sh,meta in meshes(Path(path)/(tag+'.bin')):
   ids=[sh[k][0] for k in regions]
   allv=np.concatenate(ids)
   assert len(np.unique(allv))==len(allv) and not np.intersect1d(allv,boundary(t)).size
   patches=[t[np.isin(t,i).any(1)] for i in ids]
   cache[tag,idx]=(t,t.tolist(),sh,patches,meta)
  return cache[tag,lod]
 for line in iter(f.readline,b''):
  data=json.loads(line)
  tag,lod,kind,opt=[data[k] for k in ['model','lod','test','config']]
  key=(tag,lod)
  t,faces,sh,patches,meta=get(tag,lod)
  v=np.frombuffer(f.read(struct.unpack('<I',f.read(4))[0]),'<f').reshape(-1,3).astype(float)*1000
  if key not in original:
   original[key]=v
   pivot[key]=data['pivots']
  assert pivot[key]==data['pivots']
  if kind=='origin':
   base[key]=v
   if list(opt) in [['Biceps'],['Quadriceps']]:
    j=np.where((v!=original[key]).any(axis=1))[0]
    bones={n:np.array(head)*1000 for n,_,head in meta['bones']}
    target='ForeL' if 'Biceps' in opt else 'ShinL'
    assert v[j,1].min()>bones[target][1],(tag,target,v[j,1].min(),bones[target][1])
  start=base[key]
  observed=[]
  err=[]
  residual=v-start
  for r,tri in zip(regions,patches):
   dv=vol(v,tri)-vol(start,tri)
   observed.append(round(dv,4))
   err.append(abs(dv-data['ml'][r]))
   if data['ml'][r]!=0:residual[sh[r][0]]=0
  err.append(abs(sum(data['ml'].values())-vol(v,t)+vol(start,t)))
  b=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)
  bad=[(a,c) for a,c in b.overlap(b) if a<c and not set(faces[a]).intersection(faces[c])]
  first='-' if not bad else ' '.join(map(str,t[list(bad[0])].ravel()))
  out.writerow([tag,lod,kind,*[opt.get(k,0) for k in ['Fat','Distribution','ArmShare','Biceps','Quadriceps','Abdominal']],*observed,round(max(err),5),round(np.max(abs(residual)),6),len(bad),first,round(max(map(abs,data['weights'].values())),5)])
  if kind=='origin':file.flush()
