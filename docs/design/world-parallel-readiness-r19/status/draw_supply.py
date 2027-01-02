from pathlib import Path
import csv,json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;D=P.parent/'supply'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
row=next(csv.DictReader((D/'SAME-ANCHOR-FACE-NEGATIVE.tsv').open(),delimiter='\t'))
p=float(row['plain_flow_m3_s']);v=float(row['hidden_lip_flow_m3_s']);x=np.linspace(0,1,401)
fig,ax=plt.subplots(1,2,figsize=(11,4.4),dpi=150)
ax[0].plot(x,1+.6*np.sin(2*np.pi*x)**2,label='未観測の隆起あり',lw=3)
ax[0].plot(x,np.ones_like(x),label='平坦と仮定',lw=3)
ax[0].scatter([0,.5,1],[1,1,1],c='#154a79',s=55,label='同じ3観測点')
ax[0].set_title('3点だけでは、水の通り道は分からない',fontproperties=f)
ax[0].set_ylabel('鞍部の高さ (m)',fontproperties=f);ax[0].set_xlabel('面の位置',fontproperties=f);ax[0].legend(prop=f)
b=ax[1].bar([0,1],[p,v],color=['#d99a43','#277ca6'])
ax[1].set_xticks([0,1],['平坦','隆起あり'],fontproperties=f);ax[1].set_ylabel('固定水位差での流量 (m³/s)',fontproperties=f)
ax[1].set_title('観測点が同じでも流量は大きく違う',fontproperties=f)
for k,y in enumerate([p,v]):ax[1].text(k,y+.0015,f'{y:.5f}',ha='center')
ax[1].set_ylim(0,p*1.2)
fig.suptitle('LIVS R19｜水源・供給の物理対照（合成地形）',fontproperties=f,fontsize=16)
fig.text(.5,.01,'実地形を測った結果ではない。60の実水源候補はすべて未認定。',ha='center',fontproperties=f)
fig.tight_layout(rect=[0,.05,1,.92]);fig.savefig(P/'R19-supply-review.png')
