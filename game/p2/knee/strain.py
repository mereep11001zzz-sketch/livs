"""Measure the same material edges through each Win64 knee sequence."""
from pathlib import Path
import os
import sys,json,csv,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from previous import Knee

def measure(stage,log,archive,dest,witness=Path(os.devnull)):
 bodies={s:Knee(stage,s)for s in 'MF'}
 events=[r for r in map(json.loads,log.read_bytes().splitlines())if r['event']=='frame']
 def key(e):return e['subject'],json.dumps(e['options'],sort_keys=True)
 with np.load(archive,allow_pickle=False)as ar,dest.open('w',newline='')as f,witness.open('w',newline='')as diag:
  edge=csv.writer(diag)
  edge.writerow('frame subject side stage vertex1 vertex2 x_lateral_mm y_mm z_front_mm reference_mm ratio'.split())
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
     ratio=np.linalg.norm(v[a]-v[b],axis=1)/length
     r=np.sort(ratio)
     targets={276:('M0','L'),291:('M0','R'),292:('M0','R'),338:('M0','L'),511:('F1','R')}
     if targets.get(e['n'])==(e['subject'],side):
      source=next(p for model,_,p in poses(events[n]) if key(model)==key(e))
      ids=body.skin[int(e['subject'][1])][0]
      offsets=((source[a]+source[b])*.5-body.rest(e['options'])['Shin'+side])*[1 if side=='L' else -1,1,1]
      for i in np.argsort(ratio):
       if ratio[i]<=.75 or ratio[i]>=1.3:
        edge.writerow([e['n'],e['subject'],side,e['stage'],ids[a[i]],ids[b[i]],*np.round(offsets[i],3),round(length[i],4),round(ratio[i],6)])
     assert len(r)>200 and np.isfinite(r).all()
     w.writerow([e['n'],e['subject'],side,e['stage'],n,len(r),*np.round(r[[0,len(r)//20,len(r)//2,int(.95*len(r)),-1]],6)])
if __name__=='__main__':measure(*map(Path,sys.argv[sys.argv.index('--')+1:]))
