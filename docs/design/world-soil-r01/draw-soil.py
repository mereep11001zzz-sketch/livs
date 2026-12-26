#!/usr/bin/env python3
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
from PIL import Image
P=Path(__file__).resolve().parent
d=np.load(P/'soil-candidate.npz');r=json.load(open(P/'soil-review.json'))
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':13,'axes.spines.top':False,'axes.spines.right':False})
fig=plt.figure(figsize=(12,10),facecolor='#f5f6f2',layout='constrained')
gs=fig.add_gridspec(3,2,height_ratios=[1.45,.28,1.1])
ax=fig.add_subplot(gs[0,:])
colors=['#dceaf0','#9a815d','#6c805d','#c1a893','#bd7357','#e5bd63','#9ab5ad','#edf1f5']
ax.imshow(d['material'],cmap=ListedColormap(colors),vmin=0,vmax=7,interpolation='nearest',aspect='auto')
ax.set_title('母材の候補分布（地質帯・標高・傾斜・河川堆積）',fontweight='bold',loc='left')
ax.set_xticks([]);ax.set_yticks([])
for k in ax.spines:ax.spines[k].set_visible(False)
# C6-E location from candidate region coordinate, projected onto same equal-area grid.
t=next(x for x in json.load(open(P.parent/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate'] if x['id']=='C6-E')
x,y=t['lon_lat'];px=(x+180)/360*d['material'].shape[1];py=(1-np.sin(np.radians(y)))/2*d['material'].shape[0]
ax.scatter([px],[py],s=150,facecolors='none',edgecolors='#252525',linewidth=1.4);ax.annotate('C6東部',xy=(px,py),xytext=(px+180,py-170),arrowprops={'arrowstyle':'-','color':'#252525'},fontsize=12)
leg=fig.add_subplot(gs[1,:]);leg.axis('off')
for i,v in enumerate(r['materials']):
    row=i//4;col=i%4
    leg.add_patch(plt.Rectangle((col*.25,.68-row*.48),.026,.27,color=colors[v['code']],transform=leg.transAxes))
    leg.text(col*.25+.035,.82-row*.48,v['name'],transform=leg.transAxes,va='center',fontsize=11)
ax1=fig.add_subplot(gs[2,0]);ax2=fig.add_subplot(gs[2,1])
keys=['shallow','deep','coarse','fine_loam']
labels=['浅い根 0.5m','深い根 1.0m','粗い土 1.0m','壌土 1.0m']
cases=r['c6_e_cases'];xx=np.arange(4);bottom=np.zeros(4)
for c,lab,col in [(3,'季節林・草地','#c6ad66'),(5,'温帯混交林','#418666'),(6,'草原・森林移行帯','#a9c180')]:
    vals=[100*cases[k]['classes'].get(str(c),0)/cases[k]['cells'] for k in keys]
    ax1.bar(xx,vals,bottom=bottom,label=lab,color=col,width=.68)
    for x,v,b in zip(xx,vals,bottom):
        if v>=10:ax1.text(x,b+v/2,f'{v:.0f}%',ha='center',va='center',fontsize=11)
    bottom+=vals
ax1.set_ylim(0,100);ax1.set_ylabel('潜在生態区分の割合（%）');ax1.set_xticks(xx,labels,rotation=15,ha='right');ax1.set_title('同じ気象：根の深さ／土の材質',loc='left',fontweight='bold');ax1.legend(loc='upper center',bbox_to_anchor=(.5,-.23),ncol=2,fontsize=10,frameon=False)
for k,label,col,marker in zip(keys,labels,['#bd8b43','#207858','#b76343','#44649e'],['o','s','^','D']):
    vals=cases[k]['seasonal_satisfaction'];ax2.plot(range(4),np.array(vals)*100,color=col,marker=marker,label=label,lw=2.5)
ax2.set_ylim(0,105);ax2.set_xticks(range(4),['区間1','区間2','区間3','区間4']);ax2.set_ylabel('水需要充足率（%）');ax2.set_title('4季節の水不足を比較',loc='left',fontweight='bold');ax2.grid(axis='y',alpha=.2);ax2.legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=2,fontsize=10,frameon=False)
fig.suptitle('LIVS｜WORLD64　土壌と植生の成立条件\n設計候補・C6東部884セル　実測土壌・実際の森林分布ではない',fontsize=19,fontweight='bold')
path=P/'LIVS-WORLD-SOIL-01.png';fig.savefig(path,dpi=125);plt.close(fig)
im=Image.open(path).convert('RGB');im.quantize(colors=256,dither=Image.Dither.NONE).save(path,optimize=True)
