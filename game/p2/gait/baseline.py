"""P2.32 Win64. Recover horizontal contact drift from the foot camera.
No images or resampling. Each pair uses exactly the same skin vertices.
"""
import json,sys,hashlib,csv
from pathlib import Path
import numpy as np
g=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(g/'thorax'))
from layers import parts

def load(bake):
 files=json.loads((g/'dist/LIVS-P2.32-Win64.json').read_bytes())['baked']
 tables={}
 for sex in 'MF':
  p=bake/(sex+'.bin')
  assert hashlib.sha256(p.read_bytes()).hexdigest()==files[p.name]['sha256']
  m,l=parts(p)
  y=next(p[2][1] for p in m['bones'] if p[0]=='HandL')*1000
  for j,(v,t,_,_,_) in enumerate(l[:2]):
   ids=np.flatnonzero((v[:,1]<150)|((abs(v[:,0])>217)&(v[:,1]<y+57)))
   tables[sex+str(j)]=v[ids],ids
 return tables

def extract(bake,output):
 ev=g/'evidence/distal32'
 models=load(bake)
 prev={}
 with np.load(ev/'poses.npz')as poses,output.open('w',newline='') as f:
  out=csv.writer(f)
  out.writerow('frame tag side heel_mm ball_mm shared nearest_id local_dz restored_dz drift_mm advance_mm transfer'.split())
  for r in map(json.loads,(ev/'extremities-run.jsonl').read_bytes().splitlines()):
   if r['event']!='frame' or not r['stage'].endswith(('-walk','-stop')):continue
   assert r['config']['view']==6
   b=poses[r['surface_sha256']]
   assert hashlib.sha256(b.tobytes()).hexdigest()==r['surface_sha256']
   xyz=b.view('<f').reshape(-1,3).astype(float)*1000
   cursor=0
   dz=r['pose']['87']*.83/30*1000
   for actor in r['models']:
    assert actor['visible']
    tag=actor['sex']+str(actor['lod'])
    v,ids=models[tag]
    assert len(v)==actor['distal']
    q=xyz[cursor:cursor+len(v)]
    cursor+=len(v)
    prev_q,frame,translation=prev.get(tag,(None,None,None))
    if frame is not None:
     assert frame+1==r['n']
     assert np.allclose(translation,actor['pos'][::2],atol=1e-6)
    prev[tag]=q,r['n'],actor['pos'][::2]
    for side,d in [('R',-1),('L',1)]:
     pad=(v[:,0]*d>0)&(v[:,1]<35.)
     heel=pad&(v[:,2]<=40)
     ball=pad&~heel
     h,bottom=q[heel,1].min(),q[ball,1].min()
     assert abs(min(h,bottom)-actor['sole'][int(side=='L')]*1000)<.005
     mask=np.zeros(len(v),bool) if frame is None else pad&(q[:,1]<=2.)&(prev_q[:,1]<=2.)
     data=['']*4
     if mask.any():
      active=np.flatnonzero(mask)
      j=active[np.argmin(q[mask,1]+prev_q[mask,1])]
      delta=q[j]-prev_q[j]
      data=[ids[j],round(delta[2],4),round(delta[2]+dz,4),round(np.hypot(delta[0],delta[2]+dz),4)]
     out.writerow([r['n'],tag,side,round(h,4),round(bottom,4),mask.sum(),*data,round(dz,4),r['stage']])
   assert cursor==len(xyz)

def summary(path):
 data=list(csv.DictReader(path.open()))
 for tag in sorted(set(r['tag'] for r in data)):
  a=[r for r in data if r['tag']==tag and r['transfer'].endswith('walk')]
  values=[float(r['drift_mm']) for r in a if r['drift_mm']]
  assert len(a)==84
  both=sum(min(float(r['heel_mm']),float(r['ball_mm']))<=2 for r in a)-42
  selected=[r for r in a if r['drift_mm']]
  print(tag,len(values),'pairs, both down',both,'of 42, drift mm median/p95/max',np.round(np.percentile(values,[50,95,100]),2),'peak on',max(selected,key=lambda r:float(r['drift_mm']))['frame'])
if __name__=='__main__':
 p=Path(sys.argv[2])
 extract(Path(sys.argv[1]),p)
 summary(p)
