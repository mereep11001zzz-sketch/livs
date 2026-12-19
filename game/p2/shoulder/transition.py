"""Use P2.26 pose captures for the additional shoulder target."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
stage,trace,dest=map(Path,sys.argv[-3:])
data={}
for sex,lod,state,step,mat,x,y,p in map(json.loads,trace.read_bytes().splitlines()):
 if lod or (state,step)!={'M':('release',11),'F':('reach',8)}[sex]:continue
 m,l=parts(stage/(sex+'.bin'))
 data[sex]=dict(ElbowReach=x,ElbowCarry=y,transforms={n:mat[i]for i,(n,b,v) in enumerate(m['bones'])if n in ('ArmL','ForeL','RollL','HandL')})
dest.write_text(json.dumps(data,indent=1)+'\n',encoding='utf8')
