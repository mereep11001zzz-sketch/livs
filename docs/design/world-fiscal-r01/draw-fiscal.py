import json
from pathlib import Path
import numpy as np, matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.colors import to_rgb
from PIL import Image
D=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
read=lambda p:json.loads((D/p).read_text())
r=read('country-fiscal-candidates.json');dist=read('fiscal-distribution.json')
atlas=read('../world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D/'../world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']; H,W=a.shape
la=np.linspace(89.9,-89.9,800);lo=np.linspace(-179.94,179.94,1600)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1)
ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
by={x['country_id']:x['tax_profile'] for x in r}
colors={'D':'#4D9C9F','C':'#5376B1','M':'#C49253','L':'#A67CA9','T':'#B96B75','R':'#819B67'}
names={'D':'所得・資産','C':'消費・事業','M':'複合税源','L':'土地・地方','T':'貿易・小規模事業','R':'資源＋複合（条件付）'}
lut=np.array([to_rgb('#E4EAF0' if k=='OCEAN' else colors.get(by.get(k),'#E0E0DE')) for k in atlas])
p=lut[g];edge=(g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1));p[edge]*=.68
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=150)
fig.text(.045,.95,'LIVS ｜ 税制・地方財源・公共予算',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'172国候補・税源6方式 × 地方財源4方式（23組合せ）',fontsize=12,color='#596975')
fig.text(.045,.881,'地図：国ごとの税源設計候補。実税収の分布ではない。',fontsize=11,color='#243849')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90));ax.axis('off')
ax.legend(handles=[Patch(facecolor=colors[k],label=f'{names[k]}：{dist["tax_counts"][k]}国') for k in colors],ncol=3,loc='lower center',bbox_to_anchor=(.5,-.14),frameon=False,fontsize=10)
data=read('fiscal-fixture-results.json')
ax=fig.add_axes([.10,.125,.34,.235],facecolor='#F5F4F0')
ax.set_title('千凪・北凪：同人数でも違う地方財源',loc='left',fontsize=12)
for i,row in enumerate(data['local']):
 y=i;own=row['own']/1000;grant=row['grant']/1000;unfunded=row['unfunded']/1000
 ax.barh(y,own,color='#5376B1',height=.52)
 ax.barh(y,grant,left=own,color='#4D9C9F',height=.52)
 ax.barh(y,unfunded,left=own+grant,color='#E1D3C2',height=.52)
 for left,v in [(0,own),(own,grant),(own+grant,unfunded)]:
  ax.text(left+v/2,y,f'{v:g}',ha='center',va='center',color='#443C33' if left==own+grant else 'white',fontsize=10)
ax.set_yticks([0,1],['千凪（仮）','北凪（仮）']);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel('千リン / 14世界日');ax.spines[['top','right','left']].set_visible(False)
ax.legend(handles=[Patch(fc='#5376B1',label='独自財源'),Patch(fc='#4D9C9F',label='交付'),Patch(fc='#E1D3C2',label='不足')],loc='upper center',bbox_to_anchor=(.5,-.24),frameon=False,ncol=3,fontsize=9)
ax=fig.add_axes([.57,.125,.36,.235],facecolor='#F5F4F0')
ax.set_title('国・地方の連結会計：内部移転は相殺',loc='left',fontsize=12)
for i,(label,segments) in enumerate([('利用可能資金',[(25,'#9AABB7'),(240,'#5376B1')]),('支払・期末残高',[(220,'#4D9C9F'),(45,'#C49253')])]):
 left=0
 for v,c in segments:
  ax.barh(i,v,left=left,color=c,height=.52);ax.text(left+v/2,i,str(v),ha='center',va='center',color='white',fontsize=10);left+=v
ax.set_yticks([0,1],['期首＋外部歳入','外部支払＋期末']);ax.set_xlim(0,265);ax.set_xticks([0,50,100,150,200,250]);ax.invert_yaxis();ax.set_xlabel('千リン / 14世界日');ax.spines[['top','right','left']].set_visible(False)
fig.text(.045,.025,'※ 全て架空の比較入力。国別税法・徴収能力・自治体予算・公共サービスの実供給は未確定。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-FISCAL-01.png';fig.savefig(path,dpi=150);plt.close(fig)
Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
