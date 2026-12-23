from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,FancyArrowPatch
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
p=Path(__file__).parent
fig,ax=plt.subplots(figsize=(13,6.5),facecolor='#f6f5ef');ax.set_facecolor('#f6f5ef');ax.set_xlim(0,12);ax.set_ylim(0,7);ax.axis('off')
ink='#173747';dark='#634c40';bleach='#dcb47e';dye='#a46e91'
ax.text(.3,6.65,'LIVS｜髪の根からの成長・施術・カット R01',fontsize=22,weight='bold',color=ink)
ax.text(.3,6.08,'根の生来の性質と施術した区間は別データ。長さと色は説明用で非実測。',fontsize=12,color=ink)
rows=[('施術直後',[(3,bleach),(2,dye)]),('自然根の伸長',[(1.5,dark),(3,bleach),(2,dye)]),('毛先のカット',[(1.5,dark),(3,bleach),(.7,dye)]),('さらに伸長・退色',[(2.5,dark),(3,bleach),(.7,'#bc99a7')])]
for i,(label,segs) in enumerate(rows):
 y=4.9-i*1.1;ax.text(.4,y+.25,label,fontsize=12,color=ink,va='center');x=3
 ax.add_patch(Rectangle((x-.35,y-.05),.3,.65,fc='#bd8b78'));ax.text(x-.22,y-.16,'根',fontsize=9,color=ink,ha='center')
 for n,c in segs:ax.add_patch(Rectangle((x,y),n,.5,fc=c,ec='white',lw=.8));x+=n
 ax.text(x+.1,y+.25,'先',fontsize=10,color=ink,va='center')
for i,(c,label) in enumerate([(dark,'自然根'),(bleach,'脱色基底'),(dye,'染料処理（退色独立）')]):
 x=3+i*2.7;ax.add_patch(Rectangle((x,.48),.25,.25,fc=c));ax.text(x+.35,.60,label,fontsize=10,va='center',color=ink)
ax.text(.4,.05,'成長は世界時刻で更新。カットは毛先を削除。LOD・保存後に状態や成長を二重に更新しない。',fontsize=10,color=ink)
fig.tight_layout();fig.savefig(p/'hair-segment-state.png',dpi=160);fig.savefig(p/'hair-segment-state.svg')
