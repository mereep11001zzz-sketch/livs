from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if Path(font).exists():
 font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
a=json.loads((P/'audit.json').read_text())['skill_gap'];a=[r for r in a if r['wait']]
fig,axs=plt.subplots(1,2,figsize=(14,6.5),gridspec_kw={'width_ratios':[1.5,1]});fig.patch.set_facecolor('#f7fafb')
ax=axs[0];n=len(a);labels=[r['hub'].split('-')[0]+' '+r['facility'].replace('WORK','職場').replace('SCHOOL','学校').replace('SHOP','商店').replace('CLINIC','診療所') for r in a]
b=ax.barh(range(n),[r['wait'] for r in a],color='#587f96')
ax.set_yticks(range(n),labels);ax.invert_yaxis();ax.set_xlabel('未入場人数');ax.set_title('残り238件の施設待ち（WORLD127）')
for i,(v,r) in enumerate(zip(b,a)):
 ax.text(v.get_width()+.7,i,f"{r['wait']}人 / 稼働{r['service_minutes']:.0f}分",va='center',fontsize=10)
ax.set_xlim(0,86);ax.grid(axis='x',alpha=.18)
ax=axs[1];lab=['現行','店舗・診療所\n本人選択','＋職場変更\n契約同意が前提']
ax.bar(range(3),[194,144,66],label='N18',color='#587f96')
ax.bar(range(3),[44]*3,bottom=[194,144,66],label='N21',color='#c68f54')
for i,v in enumerate([238,188,110]):ax.text(i,v+4,str(v),ha='center',fontweight='bold')
ax.set_xticks(range(3),lab);ax.set_ylim(0,270);ax.set_ylabel('未入場人数');ax.set_title('施設単独リプレイ比較');ax.legend(frameon=False);ax.grid(axis='y',alpha=.18)
fig.suptitle('WORLD128｜供給・建物を増やさず、現存する施設で生活を成立させる候補',fontsize=17,fontweight='bold')
fig.text(.055,.03,'注：市民全員・需要・身体条件・職員の勤務時間を維持。学校は変更しない。設備の実安全性・契約成立は未証明。',fontsize=11,color='#465968')
fig.tight_layout(rect=[0,.07,1,.93]);fig.savefig(P/'LIVS-WORLD128-facility.png',dpi=160,bbox_inches='tight')
