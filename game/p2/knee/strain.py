"""Measure the same material edges through each Win64 knee sequence."""
from pathlib import Path
import sys,json,csv,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from previous import Knee

def measure(stage,log,archive,dest):
 bodies={s:Knee(stage,s)for s in 'MF'}
 events=[r for r in map(json.loads,log.read_bytes().splitlines())if r['event']=='frame']
 def key(e):return e['subject'],json.dumps(e['options'],sort_keys=True)
 with np.load(archive,allow_pickle=False)as ar,dest.open('w',newline='')as f:
  def poses(event):
   buf=ar[event['surface_sha256']].tobytes()
   assert hashlib.sha256(buf).hexdigest()==event['surface_sha256']
   for e in event['knees']:
    body=bodies[e['subject'][0]]
    size=12*(e['count']+4*e['bodies'])
    v,m=body.decode(buf[:size],e['count'])
    yield e,body,v
    buf=buf[size:]
   assert not buf
  ref={}
  for event in events:
   if event['stage'] not in ('rest-skin','near-stand','far-stand'):continue
   for e,body,v in poses(event):
    if max(abs(e[side][0])for side in ('left','right'))>.01:continue
    bind=body.rest(e['options'])
    ids,t=body.skin[int(e['subject'][1])]
    a,b=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]).T
    length=np.linalg.norm(v[a]-v[b],axis=1)
    for side in 'LR':
     d=np.linalg.norm(.5*(v[a]+v[b])-bind['Shin'+side],axis=1)
     keep=(d<80)&(a<b)&(length>=1)
     ref[key(e),side]=(a[keep],b[keep],length[keep],event['n'])
  w=csv.writer(f)
  w.writerow('frame subject side stage reference edges min p05 median p95 max'.split())
  for event in events:
   for e,body,v in poses(event):
    for side in 'LR':
     a,b,length,n=ref[key(e),side]
     r=np.sort(np.linalg.norm(v[a]-v[b],axis=1)/length)
     assert len(r)>200 and np.isfinite(r).all()
     w.writerow([e['n'],e['subject'],side,e['stage'],n,len(r),*np.round(r[[0,len(r)//20,len(r)//2,int(.95*len(r)),-1]],6)])
if __name__=='__main__':measure(*map(Path,sys.argv[-4:]))
