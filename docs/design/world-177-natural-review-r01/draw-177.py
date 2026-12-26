"""Map from W106 territory and W108 candidate 177 decisions; no real country boundaries."""
import sys,json,pathlib,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch,Rectangle,ConnectionPatch
p,o=map(pathlib.Path,sys.argv[1:]);a=np.load(p/'territorial-allocation-candidate.npz')['territorial_index_candidate'];land=np.load(p/'combined-land-topology.npz')['landmask'];c=json.load(open(p/'recommended-country-candidates.json'))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
H,W=a.shape; display=np.zeros_like(a,dtype='uint8');display[land]=1;display[(a>=175)&land]=2
# Same pastel families: several visually separated old country colors, shared neighbors shown with boundaries
old=(a>=1)&(a<=172);display[old]=(a[old]%10)+3
colors=['#24465d','#ced4cd','#828d98']+[plt.cm.Pastel1(i/9) for i in range(10)]+['#dca23a','#d36286','#34b8a2','#8999e3','#bd91d1']
for i,r in enumerate(c):display[a==r['W106_numeric_pending_code']]=13+i
fig=plt.figure(figsize=(15,9));gs=fig.add_gridspec(2,2,height_ratios=[2,1.5],width_ratios=[1.6,1],wspace=.05,hspace=.12)
ax=fig.add_subplot(gs[0,:]);ax.imshow(display,cmap=ListedColormap(colors),vmin=0,vmax=len(colors)-1,interpolation='nearest');ax.set_xticks([]);ax.set_yticks([])
ax.set_title('全世界：既存172国と新5国（設計基準）',fontsize=16)
rr=np.isin(a,[r['W106_numeric_pending_code'] for r in c]);y,x=np.nonzero(rr);ax.add_patch(Rectangle((x.min()-10,y.min()-10),x.max()-x.min()+20,y.max()-y.min()+20,fill=False,ec='#ffe37c',lw=2));ax.annotate('下段で拡大',xy=(x.max()+10,y.mean()),xytext=(x.max()+220,y.mean()-90),color='white',bbox=dict(facecolor='#20313a',edgecolor='none',pad=4),arrowprops=dict(arrowstyle='->',color='white'),fontsize=12)
for ax,ls,ttl,pad in [(fig.add_subplot(gs[1,0]),c[:4],'湾岸の4国',35),(fig.add_subplot(gs[1,1]),c[4:],'東地中海の1国',25)]:
 m=np.isin(a,[r['W106_numeric_pending_code'] for r in ls]);y,x=np.nonzero(m);r0=max(0,y.min()-pad);r1=min(H,y.max()+pad+1);c0=max(0,x.min()-pad);c1=min(W,x.max()+pad+1)
 ax.imshow(display[r0:r1,c0:c1],cmap=ListedColormap(colors),vmin=0,vmax=len(colors)-1,interpolation='nearest',extent=[c0,c1,r1,r0]);ax.set_xticks([]);ax.set_yticks([]);ax.set_title(ttl,fontsize=14)
 for r in ls:
  i=c.index(r);yy,xx=np.nonzero(a==r['W106_numeric_pending_code']);offset=[(14,-9),(24,-10),(-100,9),(-96,10),(15,15)][i]
  ax.annotate(f'P{143+i} {r["country_name_ja"]}\n{r["reference_geographic_label"]}',(xx.mean(),yy.mean()),xytext=offset,textcoords='offset points',fontsize=9,weight='bold',color='white',bbox=dict(boxstyle='round,pad=.25',facecolor='#20313a',edgecolor=colors[13+i]),arrowprops=dict(arrowstyle='-',color=colors[13+i]))
fig.suptitle('LIVS｜WORLD108  177国の設計基準',weight='bold',fontsize=22)
fig.text(.5,.025,'旧IDと拠点は保持。新5国の国域は粗い比較候補、色付きの国境線は正式採用ではない。',ha='center',fontsize=12)
fig.subplots_adjust(top=.90,bottom=.08,left=.035,right=.965);fig.savefig(o/'world-177-design-baseline.png',dpi=160,bbox_inches='tight');plt.close(fig)
