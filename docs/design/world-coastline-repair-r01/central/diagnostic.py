import numpy as np, json,pathlib
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;S=pathlib.Path('/tmp/livs-w106-source')
W,H=3000,1500
codes=json.load(open(D/'reference-summary.json'))['codes']
rf=np.load(S/'reference-raster.npz')['source']
rr,cc=np.mgrid[0:H,0:W]
xn=cc/W*2-1;yn=1-rr/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
# IMPORTANT exact ysrc last term from source uses +yn*2, not -.
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
# ysrc source last term check: actual: .008*sin(3*pi*xn-yn*2)
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
raw=rf[sy,sx]
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
a=Image.new('L',(W,H),0);ImageDraw.Draw(a).polygon([xy(*q) for q in [(-84.5,12.7),(-79.9,12.6),(-76.8,10.1),(-74.9,7.0),(-79.5,3.3),(-83.1,4.0),(-84.8,8.6)]],fill=1)
cut=np.asarray(a,dtype=bool)[sy,sx]
land=np.load(S/'effective-physical.npz')['landmask'];atlas=np.load(D/'effective-atlas.npz')['territorial_index']
C4=ndi.label(land,structure=np.ones((3,3),int))[0]
x=np.where(cut)[1];y=np.where(cut)[0]
r0,r1=y.min()-80,y.max()+81;c0,c1=x.min()-80,x.max()+81
sl=np.s_[r0:r1,c0:c1]
print('cut bbox',y.min(),y.max(),x.min(),x.max(),'crop',r0,r1,c0,c1,'cut sum',cut.sum())
for q in ['PAN','CRI','COL','NIC','HND']:
 m=raw==codes.index(q);print(q,m.sum(),(m&land).sum(),(m&cut&~land).sum(),np.argwhere(m).min(0),np.argwhere(m).max(0),np.unique(atlas[m&land],return_counts=True))
print('island labels in cut',[(k,int(((C4==k)&cut).sum()),int((C4==k).sum())) for k in np.unique(C4[cut&land])])
fig,axs=plt.subplots(1,3,figsize=(16,6),dpi=120)
for ax in axs:
 ax.set_xlim(c0,c1);ax.set_ylim(r1,r0);ax.set_aspect('equal');ax.grid(alpha=.25)
ext=(c0,c1,r1,r0)
axs[0].imshow(land[sl],extent=ext,cmap='gray_r',interpolation='nearest')
axs[0].contour(cut[sl],[.5],extent=ext,colors=['red']);axs[0].set_title('land/cut')
rawrgb=np.zeros((*land[sl].shape,3))+0.85
for k,color in [('PAN',(1,.45,.3)),('CRI',(.7,.2,.7)),('COL',(.3,.6,.2)),('NIC',(.2,.4,.75)),('HND',(.8,.8,.25))]:rawrgb[raw[sl]==codes.index(k)]=color
axs[1].imshow(rawrgb,extent=ext,interpolation='nearest');axs[1].contour(land[sl],[.5],extent=ext,colors=['black']);axs[1].set_title('warped reference')
axs[2].imshow(atlas[sl],extent=ext,cmap='tab20',interpolation='nearest');axs[2].contour(cut[sl],[.5],extent=ext,colors=['red']);axs[2].set_title('atlas')
fig.savefig(D/'diagnostic.png')
np.savez_compressed(D/'base-crop.npz',rows=np.arange(r0,r1),cols=np.arange(c0,c1),land=land[sl],raw=raw[sl],cut=cut[sl],atlas=atlas[sl])
