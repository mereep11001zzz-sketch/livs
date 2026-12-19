"""Re-run P2.33 lower-body coverage, distinguishing forefoot roll from flat stance."""
import csv,sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gait'))
from check import meshes,conflicts

def run(stage,root,out):
 models={};last={};known={}
 with out.open('w',newline='') as f:
  rows=csv.writer(f)
  rows.writerow("frame stage actor side contact hz phase heel forefoot min_y step drift all_step length knee_dt ankle_dt pairs witness".split())
  for e in map(json.loads,(root/'run.jsonl').read_bytes().splitlines()):
   a,=e['legs'];step=e['step']
   token=a['sex']+str(a['lod'])
   if token not in models:models.update(meshes(stage,a['sex']))
   ids,ref,t=models[token]
   data=(root/('%04d.surface'%e['n'])).read_bytes()
   key=e['surface_sha256']
   assert hashlib.sha256(data).hexdigest()==key
   v=np.frombuffer(data,'<f').reshape(-1,3).astype(float)*1000
   assert len(v)==len(ref)==a['count']
   pair='';witness=''
   if '--positions' not in sys.argv:
    if (token,key) not in known:known[token,key]=conflicts(v,t)
    hits=known[token,key]
    pair=len(hits)
    if pair:witness='/'.join(str(ids[k]) for i in hits[0] for k in t[i])
   if e['stage'].endswith('-ready'):last.clear()
   xyz={k:np.array(q)*1000 for k,q in a['joints'].items()}
   for i,d in enumerate('LR'):
    contact=step['support'][i]
    mask=(ref[:,0]*(1-2*i)>0)&(ref[:,1]<.055)
    fore=ref[:,2]>.040
    heel=v[mask&~fore,1].min()
    forefoot=v[mask&fore,1].min()
    now=mask&(v[:,1]<=2.)
    prev,held,prevj=last.get(d,(v,{},xyz))
    both=now&(prev[:,1]<=2.)
    def distance(active):
     return np.linalg.norm((v-prev)[active][:,[0,2]],axis=1).max() if active.any() else ''
    here={}
    for k in np.where(now&fore)[0]:here[k]=held.get(k,v[k,[0,2]])
    drift=max((np.linalg.norm(v[k,[0,2]]-q)for k,q in here.items()),default='')
    last[d]=v,here,xyz
    err=0.
    for j,(b,c) in enumerate([('Thigh','Shin'),('Shin','Foot')]):
     length=np.linalg.norm((xyz[c+d]-xyz[b+d])/[1,a['scale'],1])
     err=max(err,abs(length-1000*a['lengths'][2*i+j]))
    motion=[np.linalg.norm(xyz[b+d]-prevj[b+d])for b in ('Shin','Foot')]
    cells=[e['n'],e['stage'],token,d,int(contact),e['hz'],step['phase'],heel,forefoot,min(heel,forefoot),distance(both&fore),drift,distance(both),err,*motion,pair,witness]
    rows.writerow([round(x,5)if isinstance(x,(float,np.floating)) else x for x in cells])
 print(out,len(known))
if __name__=='__main__':run(*map(Path,sys.argv[-3:]))
