"""Actual cross sections + control patch network; no illustrative anatomy."""
import pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split("if __name__=='__main__':")[0])
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,4,figsize=(17,8),layout='constrained')
colors={'M':'#7d8188','N':'#aa7846','P':'#2d7a94','O':'#6c4890','Q':'#267048'}
planes=[(2,.768274,'大腿最大面仮位置'),(2,.793274,'股下高候補'),(2,.810,'股分岐上部'),(2,.88354,'臀突候補'),(0,.018,'正中近傍縦断'),(0,.080,'右股関節軸近傍'),(1,-.005,'前額断'),(1,.070,'後方前額断')]
for ax,(axis,h,name) in zip(axs.flat,planes):
 for m,c in colors.items():
  d=np.load(P/f'candidate-{m}.npz');e=sec(d['exterior_v'],d['exterior_f'],h+1e-7,axis)
  if len(e):ax.add_collection(LineCollection(e*1000,colors=c,linewidths=1.25,alpha=.87))
 ax.autoscale();ax.set_aspect('equal');ax.grid(alpha=.15);ax.set_title(name+f' {h*1000:.1f}mm');coords=[i for i in range(3) if i!=axis];ax.set_xlabel('XYZ'[coords[0]]+' mm');ax.set_ylabel('XYZ'[coords[1]]+' mm')
fig.legend(handles=[plt.Line2D([0],[0],color=c,label=m) for m,c in colors.items()],loc='outside lower center',ncol=5)
fig.suptitle('WORLD138｜独立外皮の実三角形断面比較、同じ座標・旧内部の変形なし',fontsize=17);fig.savefig(P/'WORLD138-sections.png',dpi=100)
