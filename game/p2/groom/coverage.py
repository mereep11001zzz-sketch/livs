from PIL import Image
from pathlib import Path
import numpy as np,sys
for i in range(3):
 p=Path(sys.argv[1])/('mode%d.png'%i)
 a=np.array(Image.open(p)).astype(float)
 h,w=a.shape[:2]
 for x in [.1,.3,.5,.7,.9]:
  b=a[h//2-100:h//2+100,int(w*x)-80:int(w*x)+80,:3]
  print(round(b.mean(),2),round((b>120).mean(),3),end=' |')
 print()
