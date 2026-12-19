"""Compare converter output from the two fixed master sets, outside the hands."""
from pathlib import Path
import sys,json,hashlib,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'thorax'))
from layers import parts

def read(baked,version,sex):
 record=json.loads((root/'dist'/('LIVS-P2.'+version+'-Win64.json')).read_bytes())
 source=baked/(sex+'.bin')
 assert hashlib.sha256(source.read_bytes()).hexdigest()==record['baked'][source.name]['sha256']
 m,l=parts(source)
 return m,l,{n:pos for n,parent,pos in m['bones']}

for sex in ['M','F','MX','FX']:
 before,old,x=read(Path(sys.argv[-2]),'34',sex)
 after,new,y=read(Path(sys.argv[-1]),'35',sex)
 sides='L' if sex.endswith('X') else 'LR'
 assert set(y)-set(x)=={n+s for s in sides for n in ['Web','Mcp0','Dip1','Dip2','Dip3','Dip4']}
 assert not set(x)-set(y)
 for side in sides:
  for part in ['Hand','Digit0','Digit1','Tip0','Tip1']:
   n=part+side
   assert np.linalg.norm(np.array(x[n])-y[n])<1.e-6
 for n in x:
  if not n.startswith(('Digit','Tip')):assert x[n]==y[n]
 print('PASS',sex,'rig bones',len(x),'to',len(y),'retained wrist and opposition targets')
 for lod,(o,a) in enumerate(zip(old,new)):
  if lod==2:continue
  ov,ot,os,oi,ow=o
  v,t,sh,i,w=a
  assert np.array_equal(ov,v) and np.array_equal(ot,t)
  orig=np.array(list(x))[oi];now=np.array(list(y))[i]
  mask=(np.abs(ow-w).max(1)>1e-6)|(((orig!=now)&(w>1e-6)).any(1))
  distal=(v[:,1]<1000)&(v[:,1]>650)&(np.abs(v[:,0])>210)
  if len(sides)==1:distal&=v[:,0]>0
  assert not (mask&~distal).any()
  if lod>=3:assert not mask.any()
  print('PASS',sex,lod,len(v),'identical rest vertices and face indices, edited weight rows',int(mask.sum()))
