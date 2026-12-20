"""Log triangles at the measured outliers. Input is a fresh P2.47 thigh run."""
from folds import sample,patch,shape
import numpy as np,sys
from pathlib import Path
for tag,n in [('M0',234),('F0',230),('M1',573),('F1',573)]:
 folder=Path(sys.argv[1])
 ref,p=sample(folder/(tag+('-0019.sample' if tag[1]=='0' else '-0358.sample')))
 _,m=sample(folder/f'{tag}-{n:04d}.sample')
 zone=patch(folder,tag,ref,p)
 spans,area,angles=shape(m,zone)
 a,b,c=shape(p,zone)
 tri,edges,connection=zone
 print(tag,'frame',n,'<0.25',sum(area/b<.25),'acute from rest',sum((angles>90)&(c<=90)))
 for label,j in [('min area',np.argmin(area/b)),('fold',connection[np.argmax(angles),0])]:
  t=tri[j]
  print(label,t,'rest',(p[t].mean(0)*1000).round(1),'posed',(m[t].mean(0)*1000).round(1),'area',round(area[j]/b[j],4),'base mm2',round(b[j]*500000,2))
