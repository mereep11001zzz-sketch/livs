import json,matplotlib
matplotlib.use('Agg')
from pathlib import Path
from matplotlib import pyplot as plt,font_manager
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
r=json.loads((D/'culture-review.json').read_text())
fig,ax=plt.subplots(figsize=(13,6));fig.patch.set_facecolor('#f9fafb')
cats=['community','sport','arts_view','creation','nature','regional_travel'];names=['地域活動','スポーツ','鑑賞','創作','自然訪問','広域旅行'];col=['#5e8a9f','#ce9961','#ad89b6','#556eac','#5b9a75','#ac7755']
for y,k in enumerate(['balanced','community_creation','travel_nature']):
 left=0
 for f,c in zip(cats,col):
  v=r['world']['scenarios'][k][f]/1e6
  ax.barh(y,v,left=left,height=.53,color=c)
  if v>4.5:ax.text(left+v/2,y,f'{v:.1f}',ha='center',va='center',color='white',fontweight='bold',fontsize=11)
  left+=v
ax.set_yticks(range(3),['基準配分','地域・創作重視','自然・旅行重視']);ax.invert_yaxis();ax.set_xlim(0,81);ax.set_xlabel('仮の余暇需要（百万単位 / 14世界日）');ax.grid(axis='x',alpha=.14)
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in col],names,loc='lower center',bbox_to_anchor=(.5,-.24),ncol=6,frameon=False,fontsize=10)
fig.suptitle('LIVS WORLD99 ｜ 文化・芸術・スポーツ・観光',x=.035,y=.977,ha='left',fontsize=21,fontweight='bold')
fig.text(.035,.88,'172国域・528需要区｜既存の余暇需要8,100万単位を3条件で比較',fontsize=13)
fig.text(.035,.025,'30国の文化原型を保持。142の国域は個別文化・歴史未確定。実施設・来場者・個人の嗜好ではない。',fontsize=10,color='#596477')
fig.subplots_adjust(left=.19,right=.97,top=.80,bottom=.24)
fig.savefig(D/'world99-culture.png',dpi=150,facecolor=fig.get_facecolor())
