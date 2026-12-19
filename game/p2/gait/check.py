"""Check the scheduled stance, shared near-floor vertices and actual skin independently.
Run with Blender, or plain Python and --positions to skip triangle intersections."""
from pathlib import Path
import sys,numpy as np,struct,csv,hashlib,json
if '--positions' not in sys.argv:from mathutils.bvhtree import BVHTree

def meshes(bake,sex):
 with (bake/(sex+'.bin')).open('rb') as f:
  def read():return f.read(int.from_bytes(f.read(4),'little'))
  m=json.loads(read())
  y=next(row[2][1] for row in m['bones'] if row[0]=='ThighL')
  for lod in [0,1]:
   v=np.frombuffer(read(),'<f').reshape(-1,3)
   read();read();read()
   tri=np.frombuffer(read(),'<i').reshape(-1,3)
   for k in json.loads(read()):read();read()
   mask=(v[:,1]<y+.124)&(np.abs(v[:,0])<.255)
   ix=np.flatnonzero(mask)
   mp=np.full(len(v),-1)
   mp[ix]=np.arange(len(ix))
   yield sex+str(lod),(ix,v[ix],mp[tri[mask[tri].all(1)]].tolist())

def conflicts(v,t):
 tree=BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
 return [(i,j)for i,j in tree.overlap(tree) if i<j and not set(t[i]).intersection(t[j])]

def row_details(bake,folder,output):
 models={}
 prev={}
 planted={}
 packed={}
 cache={}
 if folder.is_dir():
  log=folder/'run.jsonl'
  archive=None
 else:
  log=folder.parent/'gait-run.jsonl'
  archive=np.load(folder)
 with output.open('w',newline='') as f:
  rows=csv.writer(f)
  rows.writerow('frame stage actor side state phase travel contact stance_id heel ball plant_height stance_dt anchored shared shared_id shared_dt length_error knee_angle knee_dt ankle_dt hip_x yaw chest_yaw roll intersections witness'.split())
  for r in map(json.loads,log.read_bytes().splitlines()):
   if r['event']!='frame':continue
   step=r['step']
   h=r['surface_sha256']
   data=(folder/f"{r['n']:04d}.surface").read_bytes() if archive is None else archive[h].tobytes()
   assert hashlib.sha256(data).hexdigest()==h
   if archive is None and '--pack' in sys.argv:packed[h]=np.frombuffer(data,'u1')
   cursor=0
   for a in r['legs']:
    actor=a['sex']+str(a['lod'])
    if actor not in models:models.update(meshes(bake,a['sex']))
    ids,rest,t=models[actor]
    assert len(ids)==a['count']
    v=np.frombuffer(data,'<f',count=len(ids)*3,offset=cursor).reshape(-1,3).astype(float)*1000
    cursor+=12*len(v)
    pairs=None
    if '--positions' not in sys.argv:
     if (actor,h) not in cache:cache[actor,h]=conflicts(v,t)
     pairs=cache[actor,h]
    joints={k:np.array(p)*1000 for k,p in a['joints'].items()}
    start=r['stage'].endswith('-ready') or actor not in prev or prev[actor][0]!=r['n']-1
    old=v if start else prev[actor][1]
    oldj=joints if start else prev[actor][2]
    for i,side in enumerate('LR'):
     contact=step['support'][i]
     mask=(rest[:,0]*(1-2*i)>0)&(rest[:,1]<.035)
     heel=mask&(rest[:,2]<=.040)
     ball=mask&~heel
     low=[v[heel,1].min(),v[ball,1].min()]
     assert np.allclose(low,np.array(a['heel_ball'][2-2*i:4-2*i])*1000,atol=.03), (actor,r['n'],low,a['heel_ball'])
     flat=[0,2]
     key=(actor,i)
     if start or not contact:planted.pop(key,None)
     anchor=['']*4
     if contact:
      new=key not in planted
      if new:
       selected=np.flatnonzero(mask)
       j=selected[v[selected,1].argmin()]
       planted[key]=(j,v[j,flat])
      j,p=planted[key]
      anchor=[ids[j],v[j,1],0. if new else np.linalg.norm(v[j,flat]-old[j,flat]),np.linalg.norm(v[j,flat]-p)]
     shared=np.flatnonzero(mask&(v[:,1]<=2.)&(old[:,1]<=2.)) if not start else []
     near=['','']
     if len(shared):
      j=shared[np.argmin(v[shared,1]+old[shared,1])]
      near=[ids[j],np.linalg.norm(v[j,flat]-old[j,flat])]
     delta=[]
     for b,c in [('Thigh','Shin'),('Shin','Foot')]:
      delta.append((joints[c+side]-joints[b+side])/[1,a['scale'],1])
     lengths=np.linalg.norm(delta,axis=1)
     err=np.max(np.abs(lengths-1000*np.array(a['lengths'][2*i:2*i+2])))
     knee=np.degrees(np.arccos(np.clip(np.dot(*delta)/lengths.prod(),-1,1)))
     motion=[np.linalg.norm(joints[b+side]-oldj[b+side]) for b in ('Shin','Foot')]
     witness=''
     if pairs:
      witness='/'.join(str(ids[k])for j in pairs[0] for k in t[j])
     vals=[r['n'],r['stage'],actor,side,step['state'],step['phase'],step['travel'],int(contact),anchor[0],*low,*anchor[1:],len(shared),*near,err,knee,*motion,joints['Root'][0]-1000*a['origin'][0],*np.degrees([a['pelvis'][1],a['chest'][1],a['pelvis'][2]]),len(pairs) if pairs is not None else '',witness]
     rows.writerow([round(x,5) if isinstance(x,(float,np.floating)) else x for x in vals])
    prev[actor]=(r['n'],v,joints)
   assert cursor==len(data)
 if packed:np.savez_compressed(output.parent/'legs.npz',**packed)

if __name__=='__main__':row_details(*map(Path,sys.argv[-3:]))
