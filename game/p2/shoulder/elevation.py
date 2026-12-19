"""Read actual arm elevations off the recorded shoulder and elbow pivots."""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
stage,src,dst=map(Path,sys.argv[-3:])
with dst.open('w',newline='')as f:
 out=csv.writer(f)
 out.writerow('sex lod state side angle_deg offset_from_horizontal_mm'.split())
 for tag,lod,state,mat,x,y,p in map(json.loads,src.read_bytes().splitlines()):
  if state not in ['rest','half','raise','both']:continue
  m,l=parts(stage/(tag+'.bin'))
  def pivot(n):
   j=next(i for i,b in enumerate(m['bones'])if b[0]==n)
   return np.r_[m['bones'][j][2],1]@np.array(mat[j])
  for side in 'LR':
   d=pivot('Fore'+side)-pivot('Arm'+side)
   theta=np.rad2deg(np.arccos(np.clip(-d[1]/np.linalg.norm(d),-1,1)))
   out.writerow([tag,lod,state,side,round(theta,5),round(d[1]*1000,5)])
