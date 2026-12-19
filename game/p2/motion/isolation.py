"""Check non-target displacement and visible, bilateral fingertip excursion from mesh.gd."""
from pathlib import Path
import sys,numpy as np
if not __debug__:raise RuntimeError('assertions required')
def examine(path):
 with path.open('rb') as f:
  def u():return int.from_bytes(f.read(4),'little')
  f.read(4*u())
  n=u()
  frames=[]
  for i in range(61):
   assert u()==i
   frames.append(np.frombuffer(f.read(n*12),'<f').reshape(n,3).astype(float))
  assert not f.read(1)
 p=frames[0]
 dist=np.linalg.norm(frames[41:51]-p,axis=2)*1000
 foot=dist[:,p[:,1]<.6].max()
 left=dist[-1,p[:,0]>.248].max()
 right=dist[-1,p[:,0]<-.248].max()
 print(path.stem,'max lower leg drift (mm)',round(foot,6),'max hand excursion (mm)',round(left,3),round(right,3))
 return foot<.01 and min(left,right)>30
results=[examine(Path(sys.argv[1])/(tag+'.raw')) for tag in ('M0','M1','F0','F1')]
if '--require' in sys.argv:assert all(results)
