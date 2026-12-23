import numpy as np
from PIL import Image
from scipy.ndimage import label
import json
from pathlib import Path
def mask(im,i,th,cuts):
    h,w=im.shape[:2];v=im[:,cuts[i]:cuts[i+1]]
    bg=np.median(np.concatenate([v[:15].reshape(-1,3),v[:,:6].reshape(-1,3),v[:,-6:].reshape(-1,3)]),axis=0)
    m=np.linalg.norm(v.astype(float)-bg,axis=2)>th
    ids,num=label(m);counts=np.bincount(ids.ravel());counts[0]=0;m=ids==counts.argmax()
    y,x=np.where(m); box=[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]
    crop=m[box[1]:box[3],box[0]:box[2]]
    # use appearance bounds, normalize image height only, do not claim physical scale.
    W=round(crop.shape[1]*600/crop.shape[0])
    grid=np.array(Image.fromarray(crop.astype('uint8')*255).resize((W,600),Image.Resampling.NEAREST))>0
    out=np.zeros((600,600),bool);off=(600-W)//2;out[:,off:off+W]=grid
    return out,box
rows=[]
for name in ['M01-underwear-four.jpg','F01-underwear-four.jpg']:
 im=np.array(Image.open(name).convert('RGB'))
 for th in [24,32,40]:
  cuts=[0,460,887,1308,1774] if name.startswith("M01") else [0,408,768,1121,1536]
  data=[mask(im,i,th,cuts) for i in range(4)]
  for a,b in [(0,3),(1,2)]:
   A=data[a][0][12:580];B=data[b][0][12:580,::-1]
   scores=[(np.logical_and(A,np.roll(B,s,axis=1)).sum()/np.logical_or(A,np.roll(B,s,axis=1)).sum(),s) for s in range(-35,36)]
   val,s=max(scores)
   rows.append(dict(file=name,threshold=th,views=[a+1,b+1],iou=round(float(val),6),shift=s,bounds=[data[a][1],data[b][1]]))
Path('silhouette-check.json').write_text(json.dumps(rows,indent=2))
print(*[r for r in rows if r['threshold']==32],sep='\n')
