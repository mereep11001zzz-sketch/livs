from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
a=json.loads((P/'nations-review.json').read_text());r=np.load(D/'world-resources-r01/resources-candidate.npz');L=r['landmask'];H,W=L.shape
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False})
bg='#f5f1e7';fg='#243b43';palette=['#a44e36','#9065a4','#b48b31','#347a9b','#36846b','#d07b3c']
la=np.linspace(89.95,-89.95,1000);lo=np.linspace(-179.95,179.95,2000)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
fig=plt.figure(figsize=(17,12),facecolor=bg)
ax=fig.add_axes([.04,.35,.92,.54]);ax.imshow(L[np.ix_(iy,ix)],extent=[-180,180,-90,90],aspect='equal',cmap=ListedColormap(['#d9eaf0','#e6dcc3']),vmin=0,vmax=1,interpolation='nearest')
ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks(np.arange(-150,180,30));ax.set_yticks(np.arange(-60,90,30));ax.grid(alpha=.24,color='#6c858e',linewidth=.55);ax.tick_params(labelsize=9,color='#94a5a7')
for s in ax.spines.values():s.set_color('#9bafb5')
# labels = numerical identifiers; table contains names in Japanese and English.
offset={'N01':(0,13),'N02':(-12,8),'N03':(-13,-12),'N04':(0,10),'N05':(12,-10),'N06':(-13,12),'N07':(5,18),'N08':(20,1),'N09':(9,-10),'N10':(-1,-14),'N11':(-15,11),'N12':(2,13),'N13':(3,-13),'N14':(13,7),'N15':(3,12),'N16':(-13,8),'N17':(12,5),'N18':(-9,8),'N19':(7,-10),'N20':(-8,12),'N21':(13,8),'N22':(-9,-13),'N23':(14,9),'N24':(12,10),'N25':(-14,7),'N26':(10,4),'N27':(10,-7),'N28':(10,-9),'N29':(-12,7),'N30':(12,-4)}
for n in a['countries']:
 x,y=n['anchor_lon_lat'];i=int(n['region'][1])-1;col=palette[i]
 ax.scatter(x,y,s=59,c=col,edgecolors='white',linewidths=.8,zorder=5)
 ax.annotate(n['id'][1:],(x,y),xytext=offset[n['id']],textcoords='offset points',ha='center',va='center',fontsize=10,color='#172b31',bbox=dict(boxstyle='round,pad=.18',facecolor='#fffaf0',edgecolor=col,linewidth=.85),arrowprops=dict(arrowstyle='-',color=col,lw=.6),zorder=6)
fig.text(.04,.95,'LIVS  |  WORLD69  主要国の原型・世界の文化圏',fontsize=24,weight='bold',color=fg)
fig.text(.04,.913,'30の国名候補と19の言語系譜候補   •   大陸・島の地理はR04固定   •   点は国の位置例、首都・国境ではない',fontsize=13,color='#586d70')
groups=[ [n for n in a['countries'] if n['region'].startswith('C'+str(i))] for i in range(1,7)]
# Two columns C1 to C3, second row C4–C6: use four vertical columns for names, with C1 occupying two.
layout=[(.045,.316,0,groups[0][:5]),(.045,.158,0,groups[0][5:]),(.281,.316,1,groups[1]),(.281,.158,2,groups[2]),(.52,.316,3,groups[3]),(.52,.158,4,groups[4]),(.765,.316,5,groups[5])]
for x,y,i,g in layout:
 label=f'C{i+1} '+('（続き）' if x==.045 and y==.158 else ['東方大陸圏','西方大陸圏','南方大陸圏','北西大陸圏','南西大陸圏','独立大陸圏'][i])
 fig.text(x,y,label,fontsize=13.5,weight='bold',color=palette[i])
 for j,n in enumerate(g):
  fig.text(x,y-.03-.0215*j,n['id'][1:]+'  '+n['name_ja'],fontsize=11.6,color=fg)
  fig.text(x+.11,y-.03-.0215*j,n['name_en'],fontsize=10.5,color='#617276')
fig.text(.765,.175,'設計範囲',fontsize=13.5,weight='bold',color=fg)
fig.text(.765,.147,'30国の原型\n19言語系譜（候補）\n正式な国数：150〜200を目安\n極地C7の国家・管轄は未決',fontsize=11.2,color='#586d70',linespacing=1.4,va="top")
fig.text(.045,.015,'文化・言語・政治制度は候補。先住の地域社会、移住、少数言語、交易・独立の歴史を残し、地理で国や個体の性格を固定しない。',fontsize=11.3,color='#586d70')
fig.savefig(P/'LIVS-WORLD-NATIONS-01.png',dpi=140,facecolor=bg);plt.close(fig)
f=P/'LIVS-WORLD-NATIONS-01.png';Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
