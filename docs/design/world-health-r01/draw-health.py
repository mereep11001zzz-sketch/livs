from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
import json
from PIL import Image
O=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12})
d=json.loads((O/'health-review.json').read_text())['comparisons']
fig=plt.figure(figsize=(11,7.8),facecolor='#f6f8fa')
fig.text(.055,.945,'LIVS  |  医療・介護と地域の供給網',fontsize=23,weight='bold',color='#142d3c')
fig.text(.055,.902,'172国・528区・6サービス / 比較用ポイント、実医療の需要・供給ではない',fontsize=12,color='#516977')
fig.text(.055,.843,'人材・設備・交通の制約を分離する（仮の作業ポイント）',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.24,.46,.67,.32]);ax.set_facecolor('#f6f8fa')
order=[('base','基準'),('staff','担当者枠改善'),('facility_access','設備・アクセス改善'),('combined','両方改善')]
for i,(k,n) in enumerate(order):
 r=d[k];a=r['served_workload_points_total']/1e6;b=(r['required_workload_points_total']-r['served_workload_points_total'])/1e6
 ax.barh(i,a,color='#4b9273',height=.57);ax.barh(i,b,left=a,color='#d2b17d',height=.57)
 ax.text(a/2,i,f'{a:.2f}',ha='center',va='center',weight='bold',color='white')
 ax.text(a+b/2,i,f'{b:.2f}',ha='center',va='center',weight='bold')
ax.set_yticks(range(4),[x[1] for x in order]);ax.invert_yaxis();ax.set_xlim(0,274);ax.set_xticks([0,50,100,150,200,250]);ax.set_xlabel('試験用ポイント（百万）');ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
fig.text(.055,.358,'緑：供給上限　 金：未接続ポイント（実人数・臨床の必要量ではない）',fontsize=11.5,color='#516977')
fig.text(.055,.285,'受診予約・紹介・実移動・提供・会計を分ける',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.055,.105,.89,.15]);ax.axis('off');ax.set_xlim(0,10);ax.set_ylim(0,1.8)
for i,t in enumerate(['地域の相談','専門施設紹介','移動・到着','提供・記録','支払・支援']):
 x=i*2+.05;ax.add_patch(FancyBboxPatch((x,.35),1.77,.95,boxstyle='round,pad=.04',facecolor='#dceaf0',edgecolor='#637f8b'))
 ax.text(x+.885,.82,t,ha='center',va='center',fontsize=11.5,weight='bold')
 if i<4:ax.annotate('',xy=(x+1.96,.83),xytext=(x+1.80,.83),arrowprops={'arrowstyle':'->','lw':1.6,'color':'#637f8b'})
fig.text(.055,.042,'3,168供給照合・204経路区間・32仮検査合格 • 実医療施設・担当者は未確定',fontsize=11,color='#516977')
p=O/'LIVS-WORLD-HEALTH-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
