from pathlib import Path
import csv, math
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
P=Path(__file__).parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
mpl.rcParams.update({'font.family':font.get_name(),'font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18,'axes.facecolor':'#f9fafb','figure.facecolor':'#ffffff','axes.unicode_minus':False})
rows=list(csv.DictReader((P/'ward-table3.csv').open()))
fig,axs=plt.subplots(1,2,figsize=(12.2,6.3),layout='constrained')
fig.get_layout_engine().set(rect=(0,.045,1,.80))
fig.suptitle('筋の量だけでは、力や伸び縮みを決められない',fontsize=22,fontweight='bold',y=.985)
fig.text(.5,.900,'人体実測参照｜Wardら 2009 Table 3（平均±標準偏差・固定標本・採用値ではない）',ha='center',fontsize=12,color='#45536a')
highlight=['Soleus','Vastus lateralis','Gluteus medius','Sartorius','Gracilis','Semitendinosus']
labels={'Soleus':'ヒラメ筋','Vastus lateralis':'外側広筋','Gluteus medius':'中殿筋','Sartorius':'縫工筋','Gracilis':'薄筋','Semitendinosus':'半腱様筋'}
colors={'hip':'#217d94','knee':'#a6503b','ankle':'#388659'}
ax=axs[0]
for g in colors:
    rr=[r for r in rows if r['group']==g]
    ax.scatter([float(r['lf_cm']) for r in rr],[float(r['pcsa_cm2']) for r in rr],label={'hip':'股関節周辺','knee':'膝関節周辺','ankle':'足関節周辺'}[g],color=colors[g],alpha=.83,s=52)
for r in rows:
    if r['muscle'] in highlight:
        x,y=float(r['lf_cm']),float(r['pcsa_cm2'])
        shift={'Soleus':(6,3),'Vastus lateralis':(10,2),'Gluteus medius':(-6,13),'Sartorius':(-26,13),'Gracilis':(6,10),'Semitendinosus':(-24,10)}[r['muscle']]
        ax.annotate(labels[r['muscle']],(x,y),xytext=shift,textcoords='offset points',fontsize=10)
ax.set(xlabel='正規化された筋線維長 (cm)',ylabel='生理学的断面積 PCSA (cm²)',xlim=(0,46),ylim=(0,60),title='28項目：筋線維長と断面積')
ax.legend(loc='upper right',fontsize=9)
ax=axs[1]; sel=[next(r for r in rows if r['muscle']==k) for k in highlight]
ys=np.arange(len(sel)); ax.barh(ys,[float(r['pcsa_cm2']) for r in sel],xerr=[float(r['pcsa_sd_cm2']) for r in sel],color=[colors[r['group']] for r in sel],alpha=.85,capsize=3)
ax.set_yticks(ys,[labels[r['muscle']] for r in sel]);ax.invert_yaxis()
ax.set(xlabel='PCSA (cm²) 平均±SD',title='筋ごとのPCSAとばらつき')
fig.text(.02,.012,'参照: Ward et al., DOI 10.1007/s11999-008-0594-8。筋線維長とPCSAは機能の指標。実際の関節トルクは筋経路・関節形状・活性にも依存。',fontsize=9,color='#45536a')
fig.savefig(P/'architecture-review.png',dpi=145);plt.close(fig)
load=list(csv.DictReader((P/'load-contrast.csv').open()))
fig,axs=plt.subplots(1,2,figsize=(12.2,6.3),layout='constrained')
fig.get_layout_engine().set(rect=(0,.055,1,.80))
fig.suptitle('同じ3kgの物を持つ場合でも、身体条件で必要な力が違う',fontsize=20,fontweight='bold',y=.985)
fig.text(.5,.900,'人工の一関節・静的釣り合い試験｜人体やLIVSの実ゲームの測定ではない',ha='center',fontsize=12,color='#45536a')
ax=axs[0]; q=math.radians(30);r=.04; B=np.array([r*math.cos(q),r*math.sin(q)]);A=np.array([0,.15]);C=np.array([.35*math.cos(q),.35*math.sin(q)])
ax.plot([0,A[0]],[0,A[1]],lw=6,color='#596b87',solid_capstyle='round',label='固定側')
ax.plot([0,C[0]],[0,C[1]],lw=7,color='#8199af',solid_capstyle='round',label='回転側')
ax.plot([A[0],B[0]],[A[1],B[1]],lw=3,color='#a6503b',label='筋の人工経路')
ax.scatter([0,B[0],A[0],C[0]],[0,B[1],A[1],C[1]],s=[85,40,40,80],c=['#24354a','#a6503b','#a6503b','#24354a'],zorder=5)
ax.annotate('3kg荷重',C,xytext=(8,4),textcoords='offset points')
ax.annotate('',xy=(C[0],C[1]-.085),xytext=C,arrowprops={'arrowstyle':'-|>','color':'#26344a','lw':2})
ax.annotate('関節中心',(0,0),xytext=(-5,-22),textcoords='offset points',ha='left'); ax.annotate('起始点 A',A,xytext=(-4,10),textcoords='offset points'); ax.annotate('停止点 B',B,xytext=(5,-20),textcoords='offset points')
ax.set_aspect('equal');ax.set(xlim=(-.06,.40),ylim=(-.05,.25),xlabel='x (m)',ylabel='y (m)',title='モーメントアームは経路から算出')
ax.legend(loc='upper left',fontsize=9)
ax=axs[1]; mapping={'short lever':('短い腕・同じ筋','#217d94'),'long lever':('長い腕・同じ筋','#a6503b'),'long lever stronger':('長い腕・筋断面大','#388659'),'long lever fatigued':('長い腕・疲労50%','#7957a6')}
for k,(lab,col) in mapping.items():
    rr=[r for r in load if r['case']==k]; ax.plot([float(r['angle_deg']) for r in rr],[float(r['required_activation'])*100 for r in rr],label=lab,lw=2.5,color=col)
ax.axhline(100,color='#24354a',linestyle='--',lw=1);ax.axhspan(100,500,color='#d85d5d',alpha=.08);ax.text(2,110,'能力不足：代替姿勢・協力・失敗',fontsize=10,color='#a6503b')
ax.set(xlabel='人工関節角度 (°)',ylabel='必要活性 (%)',ylim=(0,500),title='同じ目的・同じ荷重での比較')
ax.legend(loc='upper right',fontsize=9)
fig.text(.02,.016,'任意の人工定数を使った静的数理比較。筋線維・腱・関節を実測した個体モデルではない。21/21計算試験は生体精度や実ゲームを保証しない。',fontsize=9,color='#45536a')
fig.savefig(P/'force-review.png',dpi=145);plt.close(fig)
