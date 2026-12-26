import json
from pathlib import Path
import numpy as np, matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from PIL import Image
D=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
read=lambda p:json.loads((D/p).read_text())
r=read('country-service-candidates.json')
dist=read('policy-distribution.json')
atlas=read('../world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D/'../world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
H,W=a.shape
la=np.linspace(89.9,-89.9,800);lo=np.linspace(-179.94,179.94,1600)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1)
ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)]
from matplotlib.colors import to_rgb
by={x['country_id']:x['health_policy'] for x in r}
colors={'T':'#4D9C9F','S':'#5376B1','M':'#C49253','C':'#A67CA9'}
names={'T':'税財源・公共契約','S':'社会保険・公費補完','M':'公費・保険・民間混合','C':'地域・世帯・公費補完'}
lut=np.array([to_rgb('#E4EAF0' if k=='OCEAN' else colors.get(by.get(k),'#E0E0DE')) for k in atlas])
p=lut[g]
edge=(g!=np.roll(g,1,axis=0)) | (g!=np.roll(g,1,axis=1))
p[edge]=p[edge]*.68
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=150)
fig.text(.045,.95,'LIVS ｜ 公共サービスと社会保障の初期設計',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'172国候補・105種類の制度組合せ　｜　医療・教育・年金・失業の制度を独立して構成',fontsize=12,color='#596975')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90));ax.axis('off')
fig.text(.045,.881,'地図：医療の財源・提供方式（仮配分）',fontsize=11,color='#243849')
ax.legend(handles=[Patch(facecolor=colors[k],label=f'{names[k]}：{dist["counts"]["health"][k]}国') for k in colors],ncol=2,loc='lower center',bbox_to_anchor=(.5,-.14),frameon=False,fontsize=11)
ax=fig.add_axes([.08,.12,.36,.245],facecolor='#F5F4F0')
ax.set_title('同じ医療制度でも供給能力が異なる',loc='left',fontsize=13)
regions=read('service-fixture-results.json')['matched_region_comparison']
for i,row in enumerate(regions):
 ax.barh(i,row['service_possible'],color='#4D9C9F',height=.52)
 ax.barh(i,row['unmet'],left=row['service_possible'],color='#E1D3C2',height=.52)
 ax.text(row['service_possible']/2,i,'成立 '+str(row['service_possible'])+'件',ha='center',va='center',color='white',fontsize=12)
 ax.text(row['service_possible']+row['unmet']/2,i,'未充足 '+str(row['unmet'])+'件',ha='center',va='center',color='#443C33',fontsize=11)
ax.set_yticks([0,1],['千凪（仮）','北凪（仮）']);ax.invert_yaxis();ax.set_xlim(0,20);ax.set_xticks([0,5,10,15,20]);ax.set_xlabel('対象受診希望（件）');ax.spines[['top','right','left']].set_visible(False)

ax=fig.add_axes([.57,.12,.36,.245],facecolor='#F5F4F0')
ax.set_title('失業時：同じ生活費に対する仮給付',loc='left',fontsize=13)
for i,(label,v) in enumerate([('給付なし',0),('所得審査型',15000),('拠出型',36000)]):
 ax.barh(i,v,color='#5376B1',height=.5);ax.barh(i,49020-v,left=v,color='#E1D3C2',height=.5)
 if v:ax.text(v/2,i,f'{v:,}',ha='center',va='center',color='white',fontsize=10)
 ax.text(v+(49020-v)/2,i,f'不足 {49020-v:,}',ha='center',va='center',color='#443C33',fontsize=10)
ax.set_yticks(range(3),['給付なし','所得審査型','拠出型']);ax.set_xlim(0,49020);ax.set_xticks([0,20000,40000]);ax.invert_yaxis();ax.set_xlabel('14世界日・リン');ax.spines[['top','right','left']].set_visible(False)
fig.text(.045,.033,'※ 世界地図・国域は設計候補。財源・件数・金額も仮比較であり、実法律・実際の施設・支給・ゲーム実装ではない。',fontsize=11,color='#596975')
path=D/'LIVS-WORLD-PUBLIC-SERVICES-01.png'
fig.savefig(path,dpi=150);plt.close(fig)
im=Image.open(path).convert('RGB');im.quantize(colors=256).save(path,optimize=True)
