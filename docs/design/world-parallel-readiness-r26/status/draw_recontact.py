from pathlib import Path
import csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).resolve().parent;R=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
with (R/'cpu-physics/recontact-results/slow.csv').open() as f:
 rows=list(csv.DictReader(f))
t=[float(x['a0'])/60 for x in rows];a=lambda i:[float(x[f'a{i}'])for x in rows]
fig,ax=plt.subplots(3,1,figsize=(9.1,9.5),sharex=True,layout='constrained')
fig.patch.set_facecolor('#101b2c')
for x in ax:
 x.set_facecolor('#172b42');x.tick_params(colors='#dce6f5');x.grid(alpha=.22);x.spines[:].set_color('#60718c');x.yaxis.label.set_color('#dce6f5')
ax[0].plot(t,a(5),label='左手',color='#6febbe',lw=2);ax[0].plot(t,a(6),label='右手',color='#62a8ff',lw=2)
ax[0].plot(t,[x+y for x,y in zip(a(7),a(8))],label='台の荷重',color='#facc77',lw=2);ax[0].set_ylabel('平均荷重 N')
ax[1].plot(t,a(1),color='#9adeff',label='物体の高さ');ax[1].axhline(.72,color='#facc77',ls='--',label='台の高さ');ax[1].set_ylabel('高さ m')
ax[2].plot(t,a(64),color='#6febbe',label='水平移動');ax[2].plot(t,a(66),color='#d0a1ff',label='速度 m/s');ax[2].set_ylabel('位置 m / 速度 m/s')
for x in ax:
 x.set_xlim(18,40);x.legend(loc='upper left',facecolor='#e3ebf6',framealpha=.95,fontsize=10)
 for tick,label in [(1120,'制動'),(1250,'降ろす'),(1600,'手を離す'),(1760,'再接触'),(1940,'再移動')]:
  x.axvline(tick/60,color='#9aa8bd',alpha=.7,ls=':')
for tick,label in [(1120,'制動'),(1250,'降ろす'),(1600,'手を離す'),(1760,'再接触'),(1940,'再移動')]:
 ax[2].text(tick/60+.05,-.022,label,rotation=45,color='#f8d798',fontsize=10,ha='left')
ax[2].set_xlabel('物理操作時間（秒、世界時計とは別）\n140 Nの物体・縮約身体モデル。実人体安全性は未検証。',color='#dce6f5')
fig.suptitle('LIVS R26 | 実計算：止める → 台へ → 離す → 持ち直す',fontsize=17,color='#f5e0b6')
fig.savefig(P/'R26-荷重移行.png',dpi=150,facecolor=fig.get_facecolor())
