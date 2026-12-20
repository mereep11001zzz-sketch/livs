"""Compare FK, view foreshortening, and thumb chain rotations using archived Win64 matrices."""
import csv,sys,json,hashlib,struct
import numpy as np
from pathlib import Path
def load(stage,s):
 with (stage/(s+'.bin')).open('rb') as f:return json.loads(f.read(struct.unpack('<I',f.read(4))[0]))
def records(stage,ev):
 archive=np.load(ev/'hands.npz')
 data={s:load(stage,s)for s in 'MF'}
 for r in map(json.loads,(ev/'digits-run.jsonl').read_bytes().splitlines()):
  if r['event']!='frame':continue
  block=archive[r['fk_sha256']]
  assert hashlib.sha256(block.tobytes()).hexdigest()==r['fk_sha256']
  fk=np.frombuffer(block,'<f').reshape(-1,4,3).astype(float)
  for a,opt in zip(r['models'],r['config']['models']):
   if not a['visible']:continue
   s=a['sex']
   d=data[s]
   m={name:mat for (name,p,v),mat in zip(d['bones'],fk)}
   fk=fk[len(m):]
   t={name:mat[:3].T for name,mat in m.items()}
   rest={name:np.array(v)*1000 for name,p,v in d['bones']}
   for k,weight in opt.items():
    for b,v in d['segments'].get(k,{}).items():rest[b]+=np.array(v)*1000*weight
   x={n:t[n]@p+1000*m[n][3]for n,p in rest.items()}
   yield r,s+str(a['lod']),rest,t,x
  assert len(fk)==0
def norm(v):return v/np.linalg.norm(v)
def degrees(a):return np.degrees(np.arccos(np.clip(a,-1,1)))
def angle(u,v):return degrees(norm(u)@norm(v))
def rotation(A):return degrees((np.trace(A,axis1=-2,axis2=-1)-1.)*.5)

def compare(stage,ev,out):
 with out.open('w',newline='')as f:
  writer=csv.writer(f)
  writer.writerow('n stage tag wrist roll cmc mcp ip bend twist forearm_proj projection_error_px ui_error_deg ip_x ip_y ip_z axis_x axis_y axis_z'.split())
  for r,tag,p,t,x in records(stage,ev):
   if tag[0]!='MF'[r['config']['selected']]:continue
   e,w,h=[x[k] for k in ('ForeL','HandL','Digit2L')]
   A,B,C,D=[t[k]for k in ('HandL','Digit0L','Mcp0L','Tip0L')]
   b,k,i=[x[key]for key in ('Digit0L','Mcp0L','Tip0L')]
   wrist=angle(w-e,h-w)
   roll=rotation(t['RollL'].T@A)
   cmc,mcp,ip=rotation(A.T@B),rotation(B.T@C),rotation(C.T@D)
   bend=angle(k-b,i-k)
   v=p['Tip0L']-p['Mcp0L']
   swing=angle(B@v,C@v)
   twist=2*degrees(np.cos(np.radians(mcp*.5))/np.cos(np.radians(swing*.5)))
   # Track the distal frame and the IP pivot, separately from the path
   # measured in the hand frame. The stored face normal test remains separate.
   mark=A.T@(i-w)
   direction=A.T@D@norm(v)
   if 'cam_axis' in r:
    z=norm(r['cam_axis'])
    ui=max(abs(np.array(r['articulation'])-[wrist,cmc,mcp,ip,bend]))
    px=np.linalg.norm(np.diff(r['forearm'],axis=0)[0])
   else:
    if not r['grip']:continue
    assert r['config']['orbit']==0
    z=norm(np.array([np.sin(-.39),.035,np.cos(-.39)]))
    px=ui=None
   ratio=np.linalg.norm(np.cross(norm(w-e),z))
   expected=ratio*np.linalg.norm(w-e)*.648/r['span']
   metrics=[wrist,roll,cmc,mcp,ip,bend,twist,ratio]
   writer.writerow([r['n'],r['stage'],tag,*np.round(metrics,6),round(abs(px-expected),5) if px is not None else '',round(ui,6) if ui is not None else '',*np.round(mark,5),*np.round(direction,7)])
if __name__=='__main__':
 if not __debug__:raise RuntimeError('enable assertions')
 compare(*map(Path,sys.argv[-3:]))
