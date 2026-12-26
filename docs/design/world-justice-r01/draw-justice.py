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
r=read('country-justice-candidates.json');dist=read('justice-distribution.json')
atlas=read('../world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D/'../world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,800);lo=np.linspace(-179.94,179.94,1600)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1)
ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
by={x['country_id']:x['public_safety_profile'] for x in r}
colors={'N':'#5376B1','R':'#4D9C9F','F':'#C49253','C':'#A67CA9'}
names={'N':'全国共通','R':'地域＋国家連携','F':'連邦・構成地域分担','C':'小規模共同'}
lut=np.array([to_rgb('#E4EAF0' if k=='OCEAN' else colors.get(by.get(k),'#E0E0DE')) for k in atlas])
p=lut[g];edge=(g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1));p[edge]*=.68
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=150)
fig.text(.045,.95,'LIVS ｜ 治安・司法・地域連携',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'172国候補・治安機関4方式 × 司法4方式（15組合せ）',fontsize=12,color='#596975')
fig.text(.045,.881,'地図：治安の管轄方式（仮案）。犯罪率や安全度ではない。',fontsize=11,color='#243849')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90));ax.axis('off')
ax.legend(handles=[Patch(facecolor=colors[k],label=f'{names[k]}：{dist["public_safety_counts"][k]}国') for k in colors],ncol=2,loc='lower center',bbox_to_anchor=(.5,-.14),frameon=False,fontsize=10)
ax=fig.add_axes([.055,.085,.51,.285]);ax.axis('off')
ax.set_title('物損の例：事実と司法記録は別',loc='left',fontsize=13,pad=11)
for i,(tag,txt,c) in enumerate([('世界の事実','自転車が偶発的に破損（内部状態）','#D5E2E7'),('報告・認識','後から見たリヴが人物を誤認（未確定）','#E6DBCA'),('記録・審理','訂正や異議、独立の審理を保持','#CADBD7'),('判断・支援','帰属未立証／上訴や相談支援は別','#DAD2E2')]):
 y=.87-i*.23
 ax.text(.01,y,tag,fontsize=10,ha='left',va='center',fontweight='bold',transform=ax.transAxes)
 ax.text(.25,y,txt,fontsize=10,va='center',transform=ax.transAxes,bbox=dict(facecolor=c,edgecolor='none',boxstyle='round,pad=.45'))
ax=fig.add_axes([.63,.12,.31,.24],facecolor='#F5F4F0');ax.set_title('同じ制度でも相談枠には差がある',loc='left',fontsize=12)
for i,row in enumerate(read('justice-fixture-results.json')['capacity']):
 ax.barh(i,row['possible'],color='#4D9C9F',height=.52);ax.barh(i,row['unmet'],left=row['possible'],color='#E1D3C2',height=.52)
 ax.text(row['possible']/2,i,'成立 '+str(row['possible'])+'件',ha='center',va='center',color='white',fontsize=11)
 ax.text(row['possible']+row['unmet']/2,i,'未充足 '+str(row['unmet'])+'件',ha='center',va='center',color='#443C33',fontsize=10)
ax.set_yticks([0,1],['千凪（仮）','北凪（仮）']);ax.invert_yaxis();ax.set_xlim(0,12);ax.set_xticks([0,3,6,9,12]);ax.set_xlabel('法律相談希望（件）');ax.spines[['top','right','left']].set_visible(False)
fig.text(.045,.032,'※ 国域・制度・問い合わせ件数は架空の仮設計。実際の事件・犯罪率・警察・裁判・相談枠・ゲーム実装ではない。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-JUSTICE-01.png';fig.savefig(path,dpi=150);plt.close(fig)
Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
