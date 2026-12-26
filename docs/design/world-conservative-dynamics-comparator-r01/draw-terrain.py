import numpy as np,matplotlib,json,pathlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f8f9fa'})
w=pathlib.Path('/tmp/livs-w116-terrain-work');o=pathlib.Path('/tmp/livs-w117-root')
land=np.fromfile(w/'land.bin','u1').reshape(1500,3000).astype(bool)
paths={'D':w/'D.bin','F':w/'F.bin','K1':pathlib.Path('/tmp/livs-w117-terrain-work/K.bin'),'K2':pathlib.Path('/tmp/livs-w117-terrain-k2-work/K.bin')}
A={k:np.fromfile(p,'i2').reshape(1500,3000)for k,p in paths.items()}
labs={'D':'旧D','F':'連続F','K1':'道路・沿岸・高山K1','K2':'広域高原・南部平野K2'}
fig,ax=plt.subplots(2,4,figsize=(16,7.5),dpi=140,layout='constrained')
for i,(k,v) in enumerate(A.items()):
 v=np.ma.array(v,mask=~land);a=ax[0,i]; im=a.imshow(v[::3,::3],extent=(-180,180,-1,1),origin='upper',cmap='terrain',vmin=0,vmax=5000,aspect='auto');a.set_title(labs[k]);a.set_yticks(np.sin(np.radians([-60,0,60])),['60S','0','60N']);a.set_xticks([-120,0,120])
 a=ax[1,i];im=a.imshow(v,extent=(-180,180,-1,1),origin='upper',cmap='terrain',vmin=0,vmax=5000,aspect='auto');a.set_xlim(55,110);a.set_ylim(np.sin(np.radians(10)),np.sin(np.radians(45)));a.set_yticks(np.sin(np.radians([15,25,38,45])),['15N','25N','38N','45N']);a.set_xticks([55,70,82,100,110]);a.scatter([82,82],np.sin(np.radians([38,21])),s=30,c=['#fff','#fff'],edgecolors='#252525',linewidths=.8);a.text(83,np.sin(np.radians(38)),'高原',fontsize=9,bbox=dict(facecolor='white',alpha=.8,edgecolor='none',pad=1));a.text(83,np.sin(np.radians(21)),'南平野',fontsize=9,bbox=dict(facecolor='white',alpha=.8,edgecolor='none',pad=1));a.set_title('G01 広域範囲')
fig.colorbar(im,ax=list(ax.flat),shrink=.7,label='標高 m（5000m超は同色）');fig.suptitle('WORLD117｜広域高原・南平野を守る連続地形の比較\n実計算native標高／同じ海陸・国域・397拠点／K1・K2は正式採用前',fontsize=16,weight='bold')
fig.savefig(o/'LIVS-WORLD117-terrain-K2.png',bbox_inches='tight')
