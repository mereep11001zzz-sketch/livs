from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image
P=Path(__file__).resolve().parent
r=json.load(open(P/'calendar-review.json'))
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False})
bg='#f5f1e7';fg='#263b42'
fig=plt.figure(figsize=(13,9),facecolor=bg)
fig.text(.05,.945,'LIVS  |  WORLD68  環暦（Ring Era）',fontsize=24,weight='bold',color=fg)
fig.text(.05,.904,'共通暦の候補   •   紀元は交易圏の季節観測・日付共有   •   現代は環暦2301年（仮）',fontsize=13,color='#586d70')
ax=fig.add_axes([.06,.69,.88,.15]);ax.set_xlim(-7550,250);ax.set_ylim(0,1);ax.axis('off')
ax.plot([-7200,0],[.46,.46],color='#718d8d',lw=2)
for t,c in [(-7200,'#a75e40'),(-2300,'#387c84'),(-80,'#6e5a98'),(0,'#304957')]:
 ax.scatter(t,.46,s=80,color=c,edgecolor='white',zorder=3)
ax.annotate('紀元前4900年\n最初の都市文明候補',(-7200,.46),xytext=(-7200,.96),ha='left',va='top',fontsize=12,color=fg,arrowprops=dict(arrowstyle='-',color='#718d8d'))
ax.annotate('環暦1年\n地域間の日付基準（候補）',(-2300,.46),xytext=(-2300,.95),ha='center',va='top',fontsize=12,color=fg,arrowprops=dict(arrowstyle='-',color='#718d8d'))
ax.annotate('環暦2221年\n国際標準化の候補',(-80,.46),xytext=(-650,.06),ha='right',va='top',fontsize=11,color='#594777',arrowprops=dict(arrowstyle='-',color='#6e5a98'))
ax.annotate('環暦2301年\n現代の候補', (0,.46),xytext=(0,.96),ha='right',va='top',fontsize=12,color=fg,arrowprops=dict(arrowstyle='-',color='#718d8d'))
fig.text(.05,.625,'共通の1世界年 ＝ 4か月 × 14日 ＝ 56日',fontsize=17,weight='bold',color=fg)
fig.text(.05,.59,'1週間7日、1か月2週間。月名・曜日名はまだ仮の番号。',fontsize=12,color='#586d70')
ax=fig.add_axes([.045,.19,.91,.37]);ax.set_xlim(0,14.5);ax.set_ylim(0,6.1);ax.axis('off')
seasons=[('春','秋','#dce9d4'),('夏','冬','#f2e0be'),('秋','春','#edd5bb'),('冬','夏','#dbe7ef')]
for i,(n,s,c) in enumerate(seasons):
 x=.15+(i%2)*7.18;y=3.15-(i//2)*3.0
 ax.text(x,y+2.55,f'{i+1}月',fontsize=14,weight='bold',color=fg)
 ax.text(x+1.4,y+2.55,f'北半球：{n}　南半球：{s}',fontsize=12,color='#526a6c')
 for j in range(14):
  cx=x+(j%7)*.93;cy=y+1.1-(j//7)*.83
  ax.add_patch(Rectangle((cx,cy),.86,.70,facecolor=c,edgecolor='#c4c7bd',linewidth=.7))
  ax.text(cx+.43,cy+.35,str(j+1),ha='center',va='center',fontsize=14,color=fg)
fig.text(.05,.14,'同じ共通日付でも、地域の気候・昼夜・時差は異なる。',fontsize=13,color=fg,weight='bold')
fig.text(.05,.10,'月の29.5日周期と1年56日は独立。年が変わると同じ日付でも月相がずれる。',fontsize=12,color='#526a6c')
fig.text(.05,.043,'暦名・紀元の実際の出来事・国際採用時期・現代の表示年・年始の季節対応は比較案。地域独自の暦も併存。',fontsize=11,color='#586d70')
fig.savefig(P/'LIVS-WORLD-CALENDAR-01.png',dpi=140,facecolor=bg);plt.close(fig)
f=P/'LIVS-WORLD-CALENDAR-01.png';Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
