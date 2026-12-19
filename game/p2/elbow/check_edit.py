from pathlib import Path
import numpy as np,sys
for name in ['M0','M1','F0','F1']:
 a,b=[np.fromfile(Path(p)/(name+'.raw'),'<f').reshape(3,-1,3) for p in sys.argv[-2:]]
 err=np.linalg.norm((b-a).astype(float),axis=2)*1000
 print(name,'rest reach carry max mm',err.max(1).round(6),'affected vertices',(err>.001).sum(1))
 assert not err[0].any()
 if name[0]=='F':assert not err.any()
 else:
  assert err[1].max()<.01 and .5<err[2].max()<1.05
  if name=='M0':
   d=(b[2,4280]-a[2,4280])*1000.
   print('M0 4280 delta xyz mm',d)
   assert np.linalg.norm(d-[1.,0,0])<.01
print('PASS isolated posed edit')
