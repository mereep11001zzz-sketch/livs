from pathlib import Path
import csv,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
P=Path(__file__).resolve().parent;R=P.parent
plt.rcParams['font.family']='Noto Sans CJK JP'
a=np.load(R/'w121-recovered/ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate']
r=list(csv.DictReader(open(P/'corridor-paths.csv')));r=[x for x in r if x['route_id'].startswith('P147-6-')]
import gzip
cells=list(csv.DictReader(gzip.open(R/'w132-country/new-five-cell-policy.csv.gz','rt')))
cells=[x for x in cells if x['country_id']=='P147' and x['scenario']=='BASE']
z=np.fromfile(R/'w121-recovered/terrain-base/Hstrict-z.bin','i2').reshape(a.shape)
yy=[int(x['row']) for x in r]+[int(x['cell_id'])//3000 for x in cells];xx=[int(x['col']) for x in r]+[int(x['cell_id'])%3000 for x in cells]
x0,x1=min(xx)-4,max(xx)+5;y0,y1=min(yy)-4,max(yy)+5
b=a[y0:y1,x0:x1]; ids=np.unique(b);v=np.searchsorted(ids,b)
fig,axs=plt.subplots(1,2,figsize=(13,6),layout='constrained');ax=axs[0]
ax.imshow(v,extent=(x0-.5,x1-.5,y1-.5,y0-.5),interpolation='nearest',cmap='tab20c',alpha=.5)
co=['#a40000','#376eb2','#2e8b57','#9633a9']
for j in range(1,5):
 cr=[c for c in cells if int(c['component'])==j];ax.scatter([int(c['cell_id'])%3000 for c in cr],[int(c['cell_id'])//3000 for c in cr],s=24,color=co[j-1],label=f'適地成分 {j}')
 path=[x for x in r if x['route_id']==f'P147-6-{j}'];ax.plot([int(x['col']) for x in path],[int(x['row']) for x in path],c=co[j-1],lw=2)
 ax.scatter(int(path[-1]['col']),int(path[-1]['row']),marker='*',s=120,color=co[j-1],edgecolor='black')
ax.set_title('旧地形・6%以下の隣接セル経路\n★ 既存候補拠点（道路・国境許可ではない）')
ax.set_xlabel('W108 列');ax.set_ylabel('W108 行・南方向');ax.legend(loc='best',fontsize=8)
ax=axs[1]
h=list(csv.DictReader(open(P/'housing-land-sensitivity.csv')))
for domain,style in [('all','-'),('largest','--')]:
 for mode,c in [('standard','#bc622a'),('compact','#356a85')]:
  q=[x for x in h if x['country_id']=='P147' and x['domain']==domain and x['mode']==mode]
  ax.plot([float(x['housing_fraction'])*100 for x in q],[int(x['unplaced']) for x in q],marker='o',ls=style,c=c,label=f'{mode} / {domain}')
ax.set_title('居住用地の仮定と未配置人口\n保護30%・産業10%固定、食料と排他')
ax.set_xlabel('適地の住宅面積比率 (%)');ax.set_ylabel('比較候補の未配置人数');ax.legend(fontsize=8);ax.grid(alpha=.25)
fig.suptitle('WORLD133｜テルマリス P147：地形接続と土地面積の条件比較（設計候補）',fontsize=18)
fig.savefig(P/'WORLD133-transport.png',dpi=150)
