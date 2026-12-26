from pathlib import Path
import json,numpy as np,matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from PIL import Image
D=Path(__file__).resolve().parent;read=lambda n:json.loads((D/n).read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,800);lo=np.linspace(-179.94,179.94,1600)
iy=((1-np.sin(np.radians(la))*1)*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
p=np.empty(g.shape+(3,),dtype=np.float32);p[:]=[.89,.93,.96];p[g>0]=[.91,.90,.85];edge=((g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1)))&(g>0);p[edge]*=.80
zones=read('utility-zone-candidates.json');review=read('utility-review.json');result=read('utility-fixture-results.json')
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=155)
fig.text(.045,.95,'LIVS ｜ 電力・水道・通信・生活インフラ',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'528需要枠（356都市集客圏＋172地方集約）｜ 5億人の仮需要・供給方式を関連付ける',fontsize=12,color='#596975')
fig.text(.045,.881,'地図：356都市の供給方式候補。実接続や供給容量ではない。',fontsize=11,color='#243849')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90))
colors={'regional_and_local':'#376EA3','urban_hub_and_local':'#4D9C9F','local_and_backup':'#C49253'}
names={'regional_and_local':'広域＋局所','urban_hub_and_local':'都市拠点＋局所','local_and_backup':'独立＋予備'}
for key,co in colors.items():
 pts=[z['coord'] for z in zones if z['kind']=='urban_catchment' and z['service_architecture']==key];q=np.array(pts);ax.scatter(q[:,0],q[:,1],c=co,s=15,alpha=.9,edgecolors='#ffffff',linewidths=.35)
ax.axis('off');ax.legend(handles=[Patch(fc=co,label=f'{names[k]}：{review["architecture_counts"][k]}都市') for k,co in colors.items()],ncol=3,loc='lower center',bbox_to_anchor=(.5,-.12),frameon=False,fontsize=10)
ax=fig.add_axes([.08,.13,.35,.235],facecolor='#F5F4F0')
ax.set_title('仮都市B：停電・段階復旧の影響（充足率）',loc='left',fontsize=12)
for i,s in enumerate(result['scenarios']):
 z=s['zones']['B'];vals=[z['power_delivered']/3500*100,z['water_used']/120000*100,z['simultaneous_connections_possible']/300*100]
 for j,(val,co) in enumerate(zip(vals,['#5376B1','#4D9C9F','#C49253'])):
  ax.barh(i+(j-1)*.22,val,height=.20,color=co);ax.text(min(val+1,102),i+(j-1)*.22,f'{val:.0f}%',fontsize=9,va='center')
ax.set_yticks(range(3),['正常','停止','一部復旧']);ax.invert_yaxis();ax.set_xlim(0,116);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel('需要に対する充足率（%）');ax.spines[['top','right','left']].set_visible(False)
ax.legend(handles=[Patch(fc=c,label=l) for c,l in zip(['#5376B1','#4D9C9F','#C49253'],['電力','水','通信'])],ncol=3,loc='upper center',bbox_to_anchor=(.5,-.24),frameon=False,fontsize=9)
ax=fig.add_axes([.55,.13,.39,.235],facecolor='#F5F4F0')
ax.set_title('N08-U02：船の補給が遅れた仮比較',loc='left',fontsize=12)
days=result['minashiro_U02_ferry_delay_fixture'];x=np.arange(1,5)
ax.bar(x,[d['delivered_l']/1000 for d in days],color='#4D9C9F',width=.55,label='実供給（仮）')
ax.bar(x,[d['unmet_l']/1000 for d in days],bottom=[d['delivered_l']/1000 for d in days],color='#E1D3C2',width=.55,label='不足')
ax.plot(x,[d['closing_l']/1000 for d in days],color='#5376B1',marker='o',label='期末貯水')
for i,d in enumerate(days):
 ax.text(i+1,d['delivered_l']/2000,str(d['delivered_l']//1000),ha='center',va='center',color='white',fontsize=10)
ax.set_xticks(x,['1日\n停電','2日\n電力回復','3日\n補給遅れ','4日\n補給到着']);ax.set_ylim(0,60);ax.set_ylabel('千L');ax.spines[['top','right']].set_visible(False)
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.27),ncol=3,frameon=False,fontsize=9)
fig.text(.045,.025,'※ 架空の設計試験。需要・供給・復旧値は設備容量、実水質、建設、実運行、安全性やゲーム実装の証明ではない。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-UTILITIES-01.png';fig.savefig(path,dpi=155);plt.close(fig);Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
