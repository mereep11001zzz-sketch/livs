import sys,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import TwoSlopeNorm
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams.update({'font.size':10,'figure.facecolor':'#f7f8fa'})
base=pathlib.Path(sys.argv[1]);cl=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3])
a=[np.load(base)]+[np.load(cl/k/'climate-candidate.npz') for k in ['W','D','DW']]
# Same projected model grid and window; source motif boundaries not imposed on physics.
lon=(np.arange(600)+.5)*360/600-180;lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));lons=(lon>30)&(lon<120);lats=(lat>-6)&(lat<44);X,Y=np.meshgrid(lon[lons],lat[lats]);coast=a[0]['land_fraction'][np.ix_(lats,lons)];p0=a[0]['precip'][1][np.ix_(lats,lons)]
diffs=[v['precip'][1][np.ix_(lats,lons)]-p0 for v in a[1:]];maxv=max(1,float(np.percentile(np.abs(np.concatenate([v.ravel() for v in diffs])),99)))
fig,ax=plt.subplots(2,2,figsize=(13.6,9.4),dpi=150,layout='constrained');names=['L｜基準の夏の降水','W｜季節風変更の差','D｜地形変更の差','DW｜両変更の差']
for i,(z,b,an) in enumerate(zip(a,[p0]+diffs,ax.ravel())):
 im=an.pcolormesh(X,Y,b,cmap='Blues' if i==0 else 'RdBu',shading='auto',vmin=0 if i==0 else -maxv,vmax=max(float(np.percentile(p0,99)),1) if i==0 else maxv)
 an.contour(X,Y,coast,levels=[.5],colors='#252d32',linewidths=.6)
 u=z['wind_e'][1][np.ix_(lats,lons)];v=z['wind_n'][1][np.ix_(lats,lons)];ss=(slice(None,None,5),slice(None,None,5));q=an.quiver(X[ss],Y[ss],u[ss],v[ss],color='#303840',scale=165,width=.0023,alpha=.75)
 an.set_title(names[i],loc='left',fontweight='bold');an.set_xlim(30,120);an.set_ylim(-6,44);an.set_xlabel('LIVS経度');an.set_ylabel('LIVS緯度');fig.colorbar(im,ax=an,shrink=.82,label='mm / モデル季')
fig.suptitle('WORLD111｜同じ夏の風・降水を比較（全球モデルのC1南西部〜東部）',fontsize=17,fontweight='bold')
fig.savefig(out/'LIVS-WORLD111-summer-wind-precip.png',bbox_inches='tight')
