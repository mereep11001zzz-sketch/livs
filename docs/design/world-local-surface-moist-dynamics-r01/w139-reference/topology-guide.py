from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(1,4,figsize=(15,5),layout='constrained')
x=np.linspace(-220,220,500);y=np.linspace(-150,160,400);X,Y=np.meshgrid(x,y)
# Schematic level-set only: topology examples, NOT recommended meshing formula.
F=(X-100)**2/10000+Y**2/8100
G=(X+100)**2/10000+Y**2/8100
for ax,z,k,title in zip(axs,[765,790,800,840],[0.8,0.995,1.08,1.6],['下方: 2輪郭','股下直前: 接近','股下直後: 接続','上方: 1輪郭']):
 ax.contour(X,Y,F*G,[k],colors=['#344E68'],linewidths=2)
 ax.axvline(0,color='#9C9C9C',linestyle='--',lw=.8)
 ax.set_xlim(-220,220);ax.set_ylim(-150,160);ax.set_aspect('equal');ax.grid(alpha=.15);ax.set_title(title);ax.set_xlabel('左右 mm（概念図）');ax.set_ylabel('前後 mm（概念図）')
fig.suptitle('WORLD139｜股下位相を別検査：断面輪郭の数・間隙・接続（人工関数の模式図）',fontsize=18)
fig.text(.5,.01,'数値・輪郭は人体実測ではない。断面を連続化すれば自然な3D接合になるという証明でもない。',ha='center',fontsize=11)
fig.savefig(P/'WORLD139-topology-guide.png',dpi=130)
