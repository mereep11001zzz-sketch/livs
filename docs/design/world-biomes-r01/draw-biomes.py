from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke
from PIL import Image
P=Path(__file__).resolve().parent;r=json.load(open(P/'biome-review.json'));a=np.load(P/'biome-candidate.npz')
B=a['terrestrial_code'];F=a['water_habitat_overlay'];U=a['soil_sensitivity'];L=a['landmask'];H,W=B.shape
# Categorical potential classes with no graphic smoothing across native coastline.
hex=['#dbe9eb','#266850','#8aab63','#9cb77c','#418d8b','#608d51','#b4c787','#caba83','#d9ab65','#3f6f79','#a6b3bd','#eaeef1']
pal=np.array([colors.to_rgb(x) for x in hex])*255;rgb=pal[B].astype(np.uint8)
rgb[F==1]=[76,158,179];rgb[F==2]=[38,103,145];rgb[F==3]=[100,203,196]
# Unresolved storage does not replace terrestrial class with asserted water.
ny,nx=900,1800;la=90-(np.arange(ny)+.5)*180/ny;lo=-180+(np.arange(nx)+.5)*360/nx;iy=np.clip(((1-np.sin(np.radians(la)))*H/2).astype(int),0,H-1);ix=((lo+180)*W/360).astype(int);sel=np.ix_(iy,ix)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,10.7),facecolor='#f6f3ec')
fig.text(.045,.96,'LIVS  |  全大陸の生態圏候補 01',fontsize=26,weight='bold',color='#183f4a')
fig.text(.045,.923,'四季の気候・地形・根域の水分・水域候補を連動  /  生物種・実植生は未確定',fontsize=13,color='#526d73')
ax=fig.add_axes([.045,.39,.91,.51]);ax.imshow(rgb[sel],extent=[-180,180,-90,90],interpolation='nearest',aspect='equal')
for t in r['representative_regions']:
    x,y=t['lon_lat'];ax.scatter(x,y,s=22,marker='o',facecolor='#fff',edgecolor='#284952',linewidth=.8,zorder=5)
for t in [('C1',93,64),('C2',12,56),('C3',-1,-4),('C4',-112,47),('C5',-47,-15),('C6',91,-34),('C7',-12,-79)]:
    ax.text(t[1],t[2],t[0],weight='bold',fontsize=13,ha='center',color='#23343a',path_effects=[withStroke(linewidth=3,foreground='#ffffffbb')],zorder=6)
ax.text(-175,-84,'C7：氷床厚・実植生は未設計',fontsize=9,bbox={'fc':'#f6f3ec','ec':'none','alpha':.9})
ax.set_xticks(np.arange(-180,181,60));ax.set_yticks(np.arange(-90,91,30));ax.tick_params(labelsize=9);ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.grid(alpha=.18,color='white')
handles=[Patch(fc=hex[i],label=n) for i,n in enumerate(r['biome_names']) if i]
handles += [Patch(fc='#4c9eb3',label='元の内陸水域'),Patch(fc='#266791',label='持続水面候補'),Patch(fc='#64cbc4',label='浅水・変動域候補')]
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.302),ncol=5,fontsize=10,frameon=False,columnspacing=1.2)
# Compact soil-capacity view on the same geometry, with uncertainty pixels in amber.
ax2=fig.add_axes([.06,.075,.40,.188]);cap=a['soil_capacity_mm_proxy'][sel]
cm=colors.LinearSegmentedColormap.from_list('cap',['#dbb688','#f5edd1','#9ebaa1','#476e77'])
im=ax2.imshow(np.where(L[sel],cap,np.nan),extent=[-180,180,-90,90],cmap=cm,vmin=20,vmax=125,interpolation='nearest');ax2.set_facecolor('#dbe9eb')
u=U[sel].astype(bool);rgba=np.zeros(u.shape+(4,),float);rgba[u]=[.83,.32,.12,.75];ax2.imshow(rgba,extent=[-180,180,-90,90],interpolation='nearest')
ax2.set_xticks([]);ax2.set_yticks([]);ax2.set_title('土壌保水力の代理値（橙＝分類が変わる場所）',loc='left',fontsize=12,weight='bold',color='#183f4a');cb=fig.colorbar(im,ax=ax2,orientation='horizontal',fraction=.05,pad=.035);cb.set_label('mm（比較用）',fontsize=9);cb.ax.tick_params(labelsize=8)
tx=fig.add_axes([.50,.065,.45,.216]);tx.axis('off')
tx.text(0,.96,'17 / 17 代表地域の広い生態条件が成立',fontsize=18,weight='bold',color='#35616b')
tx.text(0,.77,'土壌保水力 ±30% で分類が変わる陸地',fontsize=11,color='#526d73')
tx.text(0,.60,f"{100*r['soil_sensitivity_changed_share']:.2f}%（C6東岸の比較地域では22.7%）",fontsize=13,weight='bold',color='#183f4a')
tx.text(0,.39,'大陸ごとの植生・生物・土壌・火災・食害・',fontsize=11,color='#526d73');tx.text(0,.28,'生育の時間変化と氷床は、次の設計で確認する。',fontsize=11,color='#526d73')
tx.text(0,.09,'白丸：17代表地域。生態境界・国境の確定ではない。',fontsize=10,color='#526d73')
fig.text(.045,.019,'水面は設計比較の範囲のみ。元の海陸マスクは変更せず、未収束の貯留域・独立浅水試験は実水域に描かない。',fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-BIOMES-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig);Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
