from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent
z=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index'];L=z==8
geo=json.load(open(D/'world-borders-r01/earth-country-geometry-reference.json'));g=next(x['geometry'] for x in geo['features'] if x['properties']['code']=='JPN')
H,W=L.shape;im=Image.new('I',(W,H),0);d=ImageDraw.Draw(im)
def xy(x,y):return ((x+180)/360*W,(1-np.sin(np.radians(y)))*H/2)
for j,p in enumerate(g['coordinates'],1):
 for i,q in enumerate(p):d.polygon([xy(*v) for v in q],fill=j if i==0 else 0)
mark=np.asarray(im).copy()
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
mark=mark[sy,sx];mark[~L]=0
for k in range(1,4):
 y,x=np.where(mark==k);print('seed',k,len(x),x.min(),x.max(),y.min(),y.max(),(x.mean(),y.mean()))
np.savez_compressed(P/'source-island-core.npz',source_island=mark.astype(np.uint8))
