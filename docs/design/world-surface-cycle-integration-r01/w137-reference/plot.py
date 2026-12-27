import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent
a=np.loadtxt(P/'thickness-index.csv',delimiter=',',skiprows=1,usecols=range(1,6))
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,ax=plt.subplots(figsize=(9,6),layout='constrained')
x=ax.imshow(a,vmin=1,vmax=2.2,cmap='viridis',interpolation='nearest')
for r in range(4):
 for c in range(5): ax.text(c,r,f'{a[r,c]:.2f}',ha='center',va='center',color='black' if a[r,c]>1.8 else 'white',fontsize=17,fontweight='bold')
ax.set_xticks(range(5),['A 内側','B','C','D','E 外側']);ax.set_yticks(range(4),['1 上方','2','3','4 下方'])
ax.set_title('Kim et al. 2014 韓国CT・臀部皮膚―筋膜の局所厚み比\nPSISに近い上内側A1 = 1｜絶対mmではない')
fig.colorbar(x,ax=ax,label='相対厚み指数')
fig.text(.03,.02,'60患者・120臀側、5×4領域の公表平均の独自作図。全臀部の脂肪や筋腹の形ではない。',fontsize=11)
fig.savefig(P/'WORLD137-thickness-index.png',dpi=140)
