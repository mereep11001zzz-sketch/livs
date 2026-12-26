from pathlib import Path
import sys,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import colors,font_manager
import numpy as np
here=Path(__file__).parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design')
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if Path(font).exists():
 font_manager.fontManager.addfont(font);plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams.update({'axes.titleweight':'bold','axes.titlesize':13,'font.size':10,'axes.unicode_minus':False})
a=np.load(base/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
old=np.load(base/'world-population-r01/population-grid.npz')['population']
z=np.load(here/'population-candidate.npz');u=z['urban_population'];r=z['rural_population'];p=u+r
ids=json.loads((base/'world-borders-r01/atlas-review.json').read_text())['id_grid_index']
v=json.loads((here/'country-grid-summary.json').read_text());area=v['cell_area_km2']
row={s['raw_id']:s for s in v['rows']}
norm=colors.LogNorm(1,4000)
cmap=plt.get_cmap('magma').copy();cmap.set_bad('#c4ced5')
def density(q):return np.ma.masked_where((a<1)|(a>172),np.maximum(q/area,1))
def panel(ax,data,title):
 im=ax.imshow(density(data),norm=norm,cmap=cmap,origin='upper',interpolation='nearest',aspect='auto')
 ax.set_title(title);ax.set_xticks([0,750,1500,2250,2999],['180°W','90°W','0°','90°E','180°E']);ax.set_yticks([0,375,750,1125,1499],['90°N','30°N','0°','30°S','90°S'])
 return im
fig=plt.figure(figsize=(18,13),dpi=135,layout='constrained',facecolor='#f6f5ef')
gs=fig.add_gridspec(3,2,height_ratios=[1,1,.8])
im=panel(fig.add_subplot(gs[0,0]),old,'A｜W72 元人口・密度');panel(fig.add_subplot(gs[0,1]),p,'B｜W105 比例再配分・総人口密度')
panel(fig.add_subplot(gs[1,0]),u,'C｜W105 都市人口（区画境界ではない）');panel(fig.add_subplot(gs[1,1]),r,'D｜W105 非都市人口')
fig.colorbar(im,ax=fig.axes,shrink=.68,label='人数 / km²（同一対数色尺度）',ticks=[1,10,100,1000,4000])
for i,k in enumerate(['N10','N08']):
 ax=fig.add_subplot(gs[2,i]);m=a==ids.index(k);ys,xs=np.nonzero(m); y0=max(0,ys.min()-4);y1=min(a.shape[0],ys.max()+5);x0=max(0,xs.min()-4);x1=min(a.shape[1],xs.max()+5)
 dd=np.ma.masked_where(~m[y0:y1,x0:x1],np.maximum(p[y0:y1,x0:x1]/area,1))
 ax.imshow(dd,norm=norm,cmap=cmap,origin='upper',interpolation='nearest',aspect='equal');ax.set_xticks([]);ax.set_yticks([])
 t=row[k];ax.set_title(f'{k} {t["name_ja"]}　{t["population"]:,}人／最多セル {t["peak_population_cell"]:,}人')
 ax.set_xlabel(f'都市 {t["urban"]:,}／非都市 {t["rural"]:,}　1セル {area:.3f} km²（粗格子）')
fig.suptitle('LIVS WORLD105｜国別人口・空間配分の比較候補\n5億／都市3.5億／非都市1.5億。灰色：海・極地等172国域外。正式採用・実施設容量の証明ではない。',fontsize=19,fontweight='bold')
fig.savefig(here/'W105-population-map.png',dpi=135)
plt.close(fig)
