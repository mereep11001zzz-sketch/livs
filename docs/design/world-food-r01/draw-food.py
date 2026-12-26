from pathlib import Path
import json,numpy as np,matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from PIL import Image
D=Path(__file__).resolve().parent;read=lambda n:json.loads((D/n).read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
F=np.load(D/'food-land-comparison.npz');eligible=F['eligibility_bits']>0;assign=F['exclusive_candidate_use'];survey=F['forest_context_survey_only']
la=np.linspace(89.9,-89.9,850);lo=np.linspace(-179.94,179.94,1700)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)];e=eligible[np.ix_(iy,ix)];s=survey[np.ix_(iy,ix)];q=assign[np.ix_(iy,ix)]
p=np.empty(g.shape+(3,),dtype=np.float32);p[:]=[.89,.93,.96];p[g>0]=[.94,.92,.88];p[s]=[.73,.81,.72];p[e]=[.88,.72,.45];p[q>0]=[.15,.39,.33]
edge=((g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1)))&(g>0);p[edge]*=.88
review=read('food-review.json');result=read('food-fixture-results.json')
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=155)
fig.text(.045,.95,'LIVS ｜ 食料生産・加工・流通候補',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'172国・528需要枠・14世界日あたり210億食相当（仮の需要比較）',fontsize=12,color='#596975')
fig.text(.045,.881,'地図：保守的な地理探索と森林潜在域の調査枠。実農地・生産量ではない。',fontsize=11,color='#243849')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90));ax.axis('off')
ax.legend(handles=[Patch(fc='#baceb8',label='森林潜在域：調査のみ'),Patch(fc='#E0B872',label='保守的探索候補'),Patch(fc='#276354',label='排他的比較区画')],ncol=3,loc='lower center',bbox_to_anchor=(.5,-.12),frameon=False,fontsize=10)
ax=fig.add_axes([.10,.125,.33,.235],facecolor='#F5F4F0');ax.set_title('4,906セル：排他的な比較区画',loc='left',fontsize=12)
names=['冷涼穀類','温暖穀類','根菜類','野菜・豆','果樹','牧草・放牧'];values=list(review['by_crop'].values())
# JSON preserves insertion order.
assert len(values)==6
ax.barh(range(6),values,color=['#507FA3','#C49253','#A67CA9','#5A9B8B','#B96B75','#819B67'],height=.59)
for i,v in enumerate(values):ax.text(v+25,i,f'{v:,}',va='center',fontsize=10)
ax.set_yticks(range(6),names);ax.invert_yaxis();ax.set_xlim(0,1650);ax.set_xlabel('比較区画（セル）');ax.spines[['top','right','left']].set_visible(False)
ax=fig.add_axes([.58,.125,.35,.235],facecolor='#F5F4F0');ax.set_title('N08-U02：船の遅延と店舗在庫（仮）',loc='left',fontsize=12)
days=result['daily_cases'][1]['days'];x=np.arange(1,5)
ax.bar(x,[d['served_kg'] for d in days],width=.55,color='#4D9C9F',label='供給')
ax.bar(x,[d['unmet_kg'] for d in days],bottom=[d['served_kg'] for d in days],width=.55,color='#E1D3C2',label='不足')
ax.plot(x,[d['closing_kg'] for d in days],color='#5376B1',marker='o',label='期末在庫')
ax.set_xticks(x,['1日','2日','3日\n補給なし','4日\n補給到着']);ax.set_ylabel('kg（仮）');ax.set_ylim(0,280);ax.spines[['top','right']].set_visible(False)
ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.23),frameon=False,fontsize=9)
fig.text(.045,.025,'※ 110国は厳しい比較条件下で割付なし。農業不能ではない。実収穫・在庫・栄養充足・ゲーム実装は未確定。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-FOOD-01.png';fig.savefig(path,dpi=155);plt.close(fig);Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
