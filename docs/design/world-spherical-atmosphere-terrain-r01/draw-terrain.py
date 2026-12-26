import numpy as np, matplotlib, pathlib, json
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'figure.facecolor':'#f8f9fa'})
root=pathlib.Path(__file__).resolve().parents[1]; w=root/'w118-recovered'; base=w/'terrain-base'; out=root/'w118-root'
land=np.fromfile(base/'D-land.bin','u1').reshape(1500,3000).astype(bool)
k2=np.fromfile(base/'K2-z.bin','i2').reshape(1500,3000); k3=np.fromfile(w/'K3-work/K.bin','i2').reshape(1500,3000)
F=np.fromfile(base/'F-z.bin','i2').reshape(1500,3000); D=np.fromfile(base/'D-z.bin','i2').reshape(1500,3000)
diff=k3.astype('i4')-k2
fig,ax=plt.subplots(2,3,figsize=(14.4,8.5),dpi=130,layout='constrained')
for a,data,title in zip(ax[0],[k2,k3,diff],['K2｜旧候補','K3｜新候補','差分｜K3 − K2']):
 im=a.imshow(np.ma.array(data,mask=~land)[::3,::3],extent=(-180,180,-1,1),origin='upper',cmap='RdBu_r' if data is diff else 'terrain',vmin=-1200 if data is diff else 0,vmax=1200 if data is diff else 5000,aspect='auto')
 a.set_title(title,weight='bold');a.set_yticks(np.sin(np.radians([-60,0,60])),['60°S','0°','60°N']);a.set_xticks([-120,0,120]);fig.colorbar(im,ax=a,shrink=.76,label='標高差 m' if data is diff else '標高 m')
for a,data,title in zip(ax[1],[F,k2,k3],['F｜実資料由来の連続地形','K2｜高原・南平野保持','K3｜沿岸・道路周辺を追加改善']):
 im=a.imshow(np.ma.array(data,mask=~land),extent=(-180,180,-1,1),origin='upper',cmap='terrain',vmin=0,vmax=5000,aspect='auto')
 a.set_xlim(55,110);a.set_ylim(np.sin(np.radians(5)),np.sin(np.radians(45)));a.set_yticks(np.sin(np.radians([10,20,30,40])),['10°N','20°N','30°N','40°N']);a.set_xticks([55,70,82,100,110]);a.set_title(title,weight='bold')
fig.colorbar(im,ax=list(ax[1]),shrink=.75,label='標高 m')
fig.suptitle(f'WORLD118｜沿岸・道路周囲の地形を比較\n同一の海陸・測点・国域／K2→K3 変更セル {np.count_nonzero(diff):,}（正式採用前）',fontsize=17,weight='bold')
fig.savefig(out/'LIVS-WORLD118-terrain.png',bbox_inches='tight')
