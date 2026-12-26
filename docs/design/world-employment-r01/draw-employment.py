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
d=json.loads((O/'employment-comparison.json').read_text())['comparisons']
fig=plt.figure(figsize=(11,7.7),facecolor='#f6f8fa')
fig.text(.06,.94,'LIVS  |  働くリヴと仕事の条件を照合',fontsize=22,weight='bold',color='#142d3c')
fig.text(.06,.891,'172国・528需要区・人口5億人 / 年齢・参加条件は仮入力',fontsize=12,color='#516977')
ax=fig.add_axes([.19,.47,.73,.33]);ax.set_facecolor('#f6f8fa')
labels=[];positions=[]
for i,(k,name) in enumerate([('younger','若年寄り'),('base','基準'),('older','高齢寄り')]):
 v=d[k];m=v['group_match_ceiling']/1e6;a=v['unmatched_available_at_group_ceiling']/1e6;b=v['unfilled_slots_at_group_ceiling']/1e6
 y=i*2.5
 for p,label,rem,color in [(y,name+' 人の枠',a,'#c49a5b'),(y+.75,'求人相当枠',b,'#b889a5')]:
  ax.barh(p,m,color='#498d73',height=.56);ax.barh(p,rem,left=m,color=color,height=.56)
  ax.text(m/2,p,f'{m:.1f}',ha='center',va='center',color='white',weight='bold')
  ax.text(m+rem+.9,p,f'{rem:.1f}',va='center',fontsize=10.5)
  labels.append(label);positions.append(p)
ax.set_yticks(positions,labels);ax.invert_yaxis();ax.set_xlim(0,275);ax.set_xticks([0,50,100,150,200,250]);ax.set_xlabel('人数・求人相当枠（百万人）');ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
fig.text(.06,.838,'同一区・同職域での接続上限（実雇用・実失業ではない）',fontsize=14,weight='bold',color='#142d3c')
fig.text(.06,.377,'緑：接続上限　 金：未接続の人の枠　 紫：不足する求人相当枠',fontsize=11.5,color='#516977')
fig.text(.06,.30,'8人・6求人枠の架空例：人数だけでは雇用が決まらない',fontsize=14,weight='bold',color='#142d3c')
ax=fig.add_axes([.06,.105,.88,.15]);ax.axis('off')
ax.text(.02,.76,'本人側',fontsize=14,weight='bold',color='#407d99');ax.text(.02,.38,'希望・技能・資格・生活予定・通勤',fontsize=11.5)
ax.text(.51,.76,'職場側',fontsize=14,weight='bold',color='#8a626e');ax.text(.51,.38,'作業・資格要件・勤務時間・財源',fontsize=11.5)
ax.text(.02,.02,'双方合意 → 4契約 / 3人就業　　2求人枠未充足（仮条件）',fontsize=12,weight='bold',color='#142d3c')
fig.text(.06,.035,'32件の合成検査合格 • 実人口構成・職場・求人・賃金は未確定',fontsize=11,color='#516977')
p=O/'LIVS-WORLD-EMPLOYMENT-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
