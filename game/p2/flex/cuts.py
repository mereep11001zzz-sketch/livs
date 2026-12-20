"""Compare the projected thigh and shank section planes to photographed frame edges."""
from pathlib import Path
from PIL import Image
import csv,json,sys,numpy as np

def scan(log,folder,out,reader=None):
 with out.open("w",newline="")as f:
  w=csv.writer(f)
  w.writerow("frame stage body leg layer end tilt_deg probes missing median_px p95_px max_px".split())
  for r in map(json.loads,log.read_bytes().splitlines()):
   if r['event']!='frame' or r['view_id']!=0 or r['layer']!=0:continue
   if reader is None:
    src=folder/f"{r['n']:04d}.jpg"
    with Image.open(src)as im:pic=np.asarray(im).astype(int)
   else:
    pic=reader(r['n'])
   assert pic.shape==(648,1152,3) and len(r['cuts'])==2
   for a,centers in enumerate(r['cuts']):
    for j,(x,y,u,v,dot) in enumerate(centers):
     center=np.array([x,y])
     axis=np.array([u-x,v-y])
     axis/=np.linalg.norm(axis)
     outward=np.array([-axis[1],axis[0]])
     if np.dot(center-[242+a*400,324],outward)<0:outward=-outward
     # Sample a central 40 mm swath. The plane can tilt away from
     # the viewer so error is relative to the line at joint depth.
     span=648/r['span']
     t=np.arange(-40,41)
     points=center+np.linspace(-.02,.02,41)[:,None,None]*span*axis+t[None,:,None]*outward
     x,y=np.floor(points).astype(int).transpose(2,0,1)
     pixels=pic[y,x]
     fg=(pixels[:,:,0]>90)&(pixels[:,:,0]>pixels[:,:,2])
     good=fg[:,:8].all(1)&~fg[:,-8:].any(1)
     if good.any():
      distance=(fg[good].sum(1)-40.5)
      error=np.abs(distance-np.median(distance))
      stats=np.median(distance),np.quantile(error,.95),max(error)
     else:stats=999.,999.,999.
     w.writerow([r['n'],r['stage'],'MF'[a],r['show_leg'],r['layer'],['upper','lower'][j],round(float(np.degrees(np.arcsin(dot))),4),len(good),int((~good).sum()),*np.round(stats,3)])
if __name__=='__main__':scan(*map(Path,sys.argv[-3:]))
