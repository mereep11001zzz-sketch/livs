from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import json
from PIL import Image
O=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12})
d=json.loads((O/'education-review.json').read_text())['comparisons']
fig=plt.figure(figsize=(11,7.8),facecolor='#f6f8fa')
fig.text(.055,.945,'LIVS  |  学校・学ぶ人・技能をつなぐ',fontsize=23,weight='bold',color='#142d3c')
fig.text(.055,.9,'R01.1 区分訂正 / 172国・528区・7教育段階・仮のコース座席数',fontsize=12,color='#516977')
fig.text(.055,.843,'教室だけでは授業が成立しない：供給条件の比較',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.24,.46,.67,.32]);ax.set_facecolor('#f6f8fa')
order=[('base','基準'),('staff_training','教員枠改善'),('room_and_access','教室・アクセス改善'),('combined','両方改善')]
for i,(k,n) in enumerate(order):
 r=d[k];a=r['total_service_ceiling']/1e6;b=r['total_unserved_seats']/1e6
 ax.barh(i,a,color='#4b9273',height=.57);ax.barh(i,b,left=a,color='#d2b17d',height=.57)
 ax.text(a/2,i,f'{a:.2f}',ha='center',va='center',weight='bold',color='white')
 ax.text(a+b/2,i,f'{b:.2f}',ha='center',va='center',weight='bold')
ax.set_yticks(range(4),[x[1] for x in order]);ax.invert_yaxis();ax.set_xlim(0,114);ax.set_xticks([0,20,40,60,80,100]);ax.set_xlabel('コース座席相当枠（百万）');ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
fig.text(.055,.385,'緑：受入上限　　金：未接続枠（実際の未就学ではない）',fontsize=12,color='#516977')
fig.text(.055,.30,'入学・出席・技能・資格を分ける',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.055,.105,.89,.15]);ax.axis('off')
from matplotlib.patches import FancyBboxPatch
ax.set_xlim(0,10);ax.set_ylim(0,1.8)
for i,txt in enumerate(['入学・予約','実授業・実習','理解・評価','修了証・資格','就業・応用']):
 x=i*2+.05
 ax.add_patch(FancyBboxPatch((x,.35),1.77,.95,boxstyle='round,pad=.04',facecolor='#dceaf0',edgecolor='#637f8b'))
 ax.text(x+.885,.82,txt,ha='center',va='center',fontsize=11.5,weight='bold')
 if i<4:ax.annotate('',xy=(x+1.96,.83),xytext=(x+1.80,.83),arrowprops={'arrowstyle':'->','lw':1.6,'color':'#637f8b'})
fig.text(.055,.042,'3,696段階照合・32件の仮検査合格 • 実学校・教員・履修履歴は未確定',fontsize=11,color='#516977')
p=O/'LIVS-WORLD-EDUCATION-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
