import csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from pathlib import Path
P=Path(__file__).parent
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
f=json.loads((P/'fixture.json').read_text());r=json.loads((P/'results.json').read_text())
rows=list(csv.DictReader(open(P/'event-log.csv')))
fig,(ax,bx)=plt.subplots(2,1,figsize=(15,9),gridspec_kw={'height_ratios':[2.5,1]})
fig.patch.set_facecolor('#f7f7f2')
colors={'work':'#446c86','shift':'#446c86','school':'#8c77bd','meal':'#d79054','lunch_packed':'#d79054','cook':'#d79054','wash':'#659ca2','ride':'#598760','exercise':'#9aaa55','leisure':'#9aaa55','rest_minigame':'#9b768d','rest_plain':'#9b768d','purchase':'#c59a4a','consult':'#ba7a72'}
ps=f['people'];idx={p['id']:i for i,p in enumerate(ps)}
for x in rows:
 if x['scenario']!='normal':continue
 i=idx[x['actor_id']];a=int(x['start_min']);b=int(x['end_min']);req=int(x['requested_min'])
 if x['status']=='ok':
  ax.barh(i,(b-a)/60,left=a/60,height=.55,color=colors[x['action']])
  if int(x['queue_min']):ax.barh(i,int(x['queue_min'])/60,left=req/60,height=.55,color='#ddd',edgecolor='#666',hatch='///')
 else:ax.scatter(req/60,i,marker='x',color='#b83b43',s=50,zorder=4)
ax.set_yticks(range(len(ps)),[p['name'] for p in ps],fontproperties=font);ax.invert_yaxis();ax.set_xticks(range(0,25,2));ax.set_xlim(0,24);ax.grid(axis='x',alpha=.25);ax.set_title('同じ世界時刻で進む8人の一日（設計試験・通常ケース）',fontproperties=font,fontsize=18,pad=12)
ax.legend(handles=[Patch(color='#446c86',label='勤務'),Patch(color='#8c77bd',label='学習'),Patch(color='#d79054',label='食事・料理'),Patch(color='#9b768d',label='休息'),Patch(color='#9aaa55',label='余暇'),Patch(color='#598760',label='乗車'),Patch(color='#c59a4a',label='買い物'),Patch(color='#659ca2',label='洗面'),Patch(color='#ba7a72',label='診察'),Patch(color='#b83b43',label='× 不成立')],ncol=10,loc='upper center',bbox_to_anchor=(.5,-.13),prop=font,fontsize=10)
ss=r['scenarios'];labels=['通常','停電','断水','横断路閉鎖','在庫不足','資金不足'];xx=range(len(ss))
bx.bar(xx,[s['ok'] for s in ss],color='#638c79',label='成立');bx.bar(xx,[s['blocked'] for s in ss],bottom=[s['ok'] for s in ss],color='#c88680',label='不成立')
for i,s in enumerate(ss):bx.text(i,s['ok']/2,f"{s['ok']}/41",ha='center',color='white',fontsize=13,fontweight='bold')
bx.set_xticks(list(xx),labels,fontproperties=font);bx.set_ylim(0,45);bx.set_yticks([0,10,20,30,41]);bx.set_title('同じ41予定・異なる条件で比較（6ケース）',fontproperties=font,fontsize=16);bx.grid(axis='y',alpha=.2);bx.legend(prop=font,loc='upper right')
fig.text(.08,.015,'候補値・予定スロットの統計。実ゲームの挙動・身体回復・交通シミュレーション・供給容量は未検証。',fontproperties=font,fontsize=11,color='#45545a')
fig.tight_layout(rect=[.04,.04,.98,.98]);fig.subplots_adjust(hspace=.5)
fig.savefig(P/'LIVS-WORLD131-life.png',dpi=150,bbox_inches='tight')
