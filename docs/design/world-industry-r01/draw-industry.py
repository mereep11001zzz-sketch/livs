from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,patches
import json
from PIL import Image
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12})
v=json.loads((D/'industry-review.json').read_text())
fig=plt.figure(figsize=(11,8),facecolor='#f6f8fa')
fig.text(.055,.94,'LIVS  |  産業・国際分業のつながり',fontsize=23,weight='bold',color='#142d3c')
fig.text(.055,.895,'172国・356都市拠点・224事業原型 • 生産・稼働・貿易は未確定',fontsize=12,color='#516977')
ax=fig.add_axes([.055,.57,.89,.26]);ax.set_xlim(-.1,10.15);ax.set_ylim(0,2.5);ax.axis('off')
nodes=[('原料・素材','資源・権利'),('部品・加工','人材・設備'),('製造・検品','電力・水・技能'),('輸送・販売','輸送・契約'),('修理・回収','履歴・再資源化')]
for i,(a,b) in enumerate(nodes):
 x=i*2.04+.04
 ax.add_patch(patches.FancyBboxPatch((x,.65),1.78,1.25,boxstyle='round,pad=.05',edgecolor='#678899',facecolor=['#e6edde','#e4ecf1','#d9e8f0','#f4e7d5','#dcece4'][i]))
 ax.text(x+.89,1.49,a,ha='center',weight='bold',fontsize=12)
 ax.text(x+.89,1.0,b,ha='center',fontsize=10.2)
 if i<4:ax.annotate('',xy=(x+2.01,1.25),xytext=(x+1.83,1.25),arrowprops={'arrowstyle':'->','lw':1.7,'color':'#536d7c'})
ax.text(.02,2.25,'共通の製造・供給契約',weight='bold',fontsize=15,color='#142d3c')
ax.text(.02,.2,'世界企業の市場調査72件：既存道路・海路528区間を参照（実輸送路・契約ではない）',fontsize=11,color='#516977')
fig.text(.055,.49,'例：Tシャツの生産試験（仮100着・30kgの原料）',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.19,.15,.72,.29]);ax.set_facecolor('#f6f8fa')
labels=['通常入荷','入荷遅延','到着・検品後'];done=[100,60,100];missing=[0,40,0]
for i,(a,b) in enumerate(zip(done,missing)):
 ax.barh(i,a,color='#4b9273',height=.58)
 if b:ax.barh(i,b,left=a,color='#d5b17c',height=.58);ax.text(a+b/2,i,f'不足 {b}着',ha='center',va='center',weight='bold',fontsize=11)
 ax.text(a/2,i,f'完成 {a}着',ha='center',va='center',color='white',weight='bold',fontsize=13)
ax.set_yticks(range(3),labels);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xticks([0,20,40,60,80,100]);ax.set_xlabel('製品数量（着）');ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
fig.text(.055,.06,'原料30kg → 製品25kg ＋ 端材5kg　|　31件の仮検査合格・実工場は未確定',fontsize=12,color='#516977')
p=D/'LIVS-WORLD-INDUSTRY-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
