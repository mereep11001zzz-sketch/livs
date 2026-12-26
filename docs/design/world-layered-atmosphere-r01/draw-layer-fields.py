import numpy as np,sys,pathlib,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','figure.facecolor':'#f7f8fa','font.size':10})
base=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);G=np.load(base/'G'/'thermal-wind-fields.npz');GL=np.load(base/'GL'/'thermal-wind-fields.npz')
lon=(np.arange(600)+.5)*360/600-180;lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));x=(lon>=30)&(lon<=120);y=(lat>=-6)&(lat<=44);X,Y=np.meshgrid(lon[x],lat[y]);ix=np.ix_(y,x);L=G['land_fraction'][ix];s=(slice(None,None,4),slice(None,None,4))
fig,axes=plt.subplots(2,2,figsize=(13.3,9.4),dpi=150,layout='constrained')
fields=[(G,'wind_e','wind_n','G｜低層の風（旧Dと同じ）'),(G,'upper_wind_e','upper_wind_n','G｜上層の風（新・広域の戻り流）'),(GL,'wind_e','wind_n','GL｜局地接続後の低層'),(GL,'upper_wind_e','upper_wind_n','GL｜上層の風（Gと同じ）')]
ma=max(np.hypot(a[u][1][ix],a[v][1][ix]).max() for a,u,v,n in fields)
for ax,(a,u,v,n) in zip(axes.ravel(),fields):
 U=a[u][1][ix];V=a[v][1][ix];M=np.hypot(U,V);im=ax.pcolormesh(X,Y,M,shading='auto',cmap='YlGnBu',vmin=0,vmax=ma);ax.contour(X,Y,L,levels=[.5],colors='#333c45',linewidths=.65);ax.quiver(X[s],Y[s],U[s],V[s],scale=200,width=.0025,color='#26323c');ax.set_title(n,loc='left',weight='bold');ax.set_xlabel('LIVS経度');ax.set_ylabel('LIVS緯度');ax.set_xlim(30,120);ax.set_ylim(-6,44)
fig.colorbar(im,ax=axes.ravel().tolist(),shrink=.72,pad=.015,label='風の強さ（モデル内 m/s）');fig.suptitle('WORLD112｜夏の低層と上層の風を別の水分輸送に使う\n実計算に使った風場・大気力学の実測ではない',fontsize=17,weight='bold');fig.savefig(out/'LIVS-WORLD112-layer-wind.png',bbox_inches='tight')
