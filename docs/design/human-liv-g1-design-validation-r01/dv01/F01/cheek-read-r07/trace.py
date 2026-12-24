"""Map the fold events in the registered crop. Mark earlier readings separately."""
from matplotlib import use
use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from pathlib import Path
import csv
import numpy as np
jp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
data=list(csv.DictReader(Path('edges-07.csv').open()))
fig,axes=plt.subplots(1,2,figsize=(9.5,8),sharey=True)
fig.subplots_adjust(left=.11,right=.955,bottom=.16,top=.803,wspace=.14)
bg='#fbfbf8'
ink='#27344a'
accent='#bd5536'
fig.patch.set_facecolor(bg)
fig.text(.081,.948,'F01    頬と耳の重なりを高さごとに追う',size=17,color=ink,fontproperties=jp)
fig.text(.081,.9,'紺は各高さで最初の遮蔽境界。水色は次の候補。画面の左右は元の原画の向き。',fontproperties=jp,color=ink,size=10)
fig.text(.081,.864,'橙の十字は原画の目印。丸と四角は第6稿と第7稿の以前の手読み。境界の探索には使っていない。',fontproperties=jp,color=ink,size=10)
for i,ax in enumerate(axes):
    side=['left','right'][i]
    rows=[q for q in data if q['screen']==side]
    for additional in [True,False]:
        a=np.array([[float(q['U']),float(q['V'])] for q in rows if (int(q['sequence'])>1)==additional])
        ax.scatter(a[:,0],a[:,1],s=20 if additional else 11,marker='o',
                  edgecolor='none',color='#65b5bc' if additional else ink,zorder=2)
    ax.set_facecolor(bg)
    ax.set_xlim([(95.,107.),(242.,254.)][i])
    ax.set_ylim(223.,177.)
    ax.grid(visible=True,axis='both',alpha=.55,lw=.6,color='#c5cbcf')
    ax.spines[['top','left','right','bottom']].set_visible(False)
    ax.tick_params(length=0,pad=5,labelsize=9)
    ax.set_title(['画面左    本人の右','画面右    本人の左'][i],fontsize=11,pad=8,color=ink,fontproperties=jp)
    if i==0:ax.set_ylabel('V   /   px',fontsize=10)
    ax.set_xlabel('U   /   px',fontsize=10)
    for y in (189.2,195.,216.4):ax.axhline(y,color='#bd8154',lw=.7,ls='--',zorder=0)
    for center,v,tag,marker,color in [([104.,249.],195.,'原画','+',accent),
                                      ([104.3,244.7],189.2,'06','o','#a05c88'),
                                      ([104.7,244.3],216.4,'07','s','#a05c88')]:
        x=center[i]
        if marker=='+':ax.scatter(x,v,s=115,marker=marker,color=color,lw=1.8,zorder=4)
        else:ax.scatter(x,v,s=54,marker=marker,facecolor=bg,edgecolor=color,lw=1.6,zorder=4)
        ax.text(x+(.45 if i==0 or tag=='原画' else -.45),v+.24,tag,fontsize=9,
                fontproperties=jp,color=color,ha='left' if i==0 or tag=='原画' else 'right',va='center')
fig.text(.081,.079,'V = 178〜225を0.5px刻みで調べ、189.2と216.4を追加。両稿の交点と面の番号は同じ。',fontproperties=jp,size=9,color=ink)
fig.text(.081,.043,'横を拡大した座標図。顔の形の原寸表示には使えない。左下の孤立点は奥行差0.21mm。頬に続く位置かは不明。',fontproperties=jp,size=9,color=ink)
fig.savefig('branches.png',dpi=112)
