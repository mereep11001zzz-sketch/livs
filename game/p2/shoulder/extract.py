"""Extract arm-space pose examples from the control build (P2.25)."""
import json,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
stage,src,out=map(Path,sys.argv[-3:])
q={}
for s in 'MF':
 meta,l=parts(stage/(s+'.bin'));names=[r[0] for r in meta['bones']]
 q[s]={}
 for tag,lod,state,mat,x,y,p in map(json.loads,src.read_bytes().splitlines()):
  if tag!=s or lod or state not in ('raise','reach','carry','stride','reverse'):continue
  m=np.array(mat)
  q[s][state]={n:mat[j] for j,n in enumerate(names) if n.startswith(('Clavicle','Arm','Fore','Roll','Hand')) and not np.allclose(m[j,:3],np.eye(3))}
out.write_text(json.dumps(q,indent=1)+'\n',encoding='utf8')
