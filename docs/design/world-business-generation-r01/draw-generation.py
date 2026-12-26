import json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch,Patch
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'generation-review.json'));S=r['sector_templates'];d=r['district_fixtures']
fig=plt.figure(figsize=(13.2,8.8),facecolor='#f3f5f5')
fig.text(.04,.95,'LIVS / WORLD79　企業を個別設計＋生成する',fontsize=23,weight='bold',color='#173149')
fig.text(.04,.907,'224の企業/ブランド原型は保持　｜　全172国・人口5億人の比較需要から展開',fontsize=13,color='#476171')
ax=fig.add_axes([.045,.67,.91,.19]);ax.axis('off');ax.set_xlim(0,1);ax.set_ylim(0,1)
boxes=[(.02,.53,.35,.40,'A　個別設計','世界企業・各国代表・地域ブランド','#dce7ef'),(.02,.03,.35,.40,'B　需要に基づく生成','歴史・人口・文化・資産・実供給','#dcebe8'),(.48,.27,.24,.46,'同じ企業の台帳','固有ID・ブランド・所有・履歴','#e0e9eb'),(.78,.27,.20,.46,'世界に反映','店・工場・雇用・取引','#d5e7dc')]
for x,y,w,h,t,l,c in boxes:
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.006,rounding_size=.02',fc=c,ec='none'))
 ax.text(x+.015,y+h*.67,t,fontsize=14,weight='bold',color='#173149',va='center')
 ax.text(x+.015,y+h*.27,l,fontsize=10.4,color='#476171',va='center')
for x,y in [(.37,.73),(.37,.23)]:
 ax.annotate('',xy=(.48,.5),xytext=(x,y),arrowprops=dict(arrowstyle='->',color='#476171',lw=1.6))
ax.annotate('',xy=(.78,.5),xytext=(.72,.5),arrowprops=dict(arrowstyle='->',color='#476171',lw=1.6))
fig.text(.04,.62,'同じ1,200人でも、資金・設備・供給・資格によって事業計画は変わる',fontsize=14,weight='bold',color='#173149')
fig.text(.05,.579,'千凪・都市街区の仮例：7件→10件',fontsize=12,weight='bold',color='#173149')
fig.text(.55,.579,'第二拠点の仮例：4件→6件',fontsize=12,weight='bold',color='#173149')
for j,f in enumerate(d):
 a=fig.add_axes([.15+j*.49,.23,.315,.305]);a.set_facecolor('#f3f5f5')
 y=np.arange(len(S));initial=[100*f['initial_result']['coverage'][k]['planned_served']/f['initial_result']['coverage'][k]['demand'] for k in S]
 later=[100*f['after_resource_transfer']['coverage'][k]['planned_served']/f['after_resource_transfer']['coverage'][k]['demand'] for k in S]
 a.barh(y,initial,color='#568c8a',height=.57)
 a.barh(y,np.array(later)-initial,left=initial,color='#a1c9bd',height=.57)
 a.barh(y,100-np.array(later),left=later,color='#e3ae87',height=.57)
 a.set_yticks(y,[v['name'] for v in S.values()],fontsize=10);a.invert_yaxis();a.set_xlim(0,100);a.set_xticks([0,25,50,75,100]);a.set_xlabel('需要に対する計画容量（%）',fontsize=10);a.tick_params(axis='y',length=0)
 for sp in a.spines.values():sp.set_visible(False)
 for yi,val in zip(y,later):a.text(min(val+1,96),yi,f'{val:.0f}%',va='center',fontsize=8.6,color='#173149',ha='left' if val<95 else 'right')
fig.legend(handles=[Patch(color='#568c8a',label='初期の計画容量'),Patch(color='#a1c9bd',label='追加資源後の増加'),Patch(color='#e3ae87',label='不足が残る分')],loc='lower center',bbox_to_anchor=(.5,.124),ncol=3,frameon=False,fontsize=11)
fig.text(.045,.080,'資源がない事業を無理に生成しない。不足理由と代替を残し、既存の企業名・ID・履歴は再生成しない。',fontsize=12,weight='bold',color='#173149')
fig.text(.045,.03,'仮の事業計画・容量比較。実際の会社設立・商取引・施設稼働・供給・ゲーム実装は未検証。',fontsize=9.5,color='#476171')
fn=P/'LIVS-WORLD-BUSINESS-GENERATION-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
