from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).resolve().parent;B=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False})
fig,(a,b)=plt.subplots(2,1,figsize=(10,9),gridspec_kw={'height_ratios':[1,1.6]})
fig.patch.set_facecolor('#f2f5f9')
a.set_xlim(-1,1);a.set_ylim(-1,3);a.axis('off')
a.set_title('R17｜同じ瞬間でも地域の暦は違う',fontsize=22,loc='left',weight='bold')
for y,name,before,after,c in [(2,'世界標準','12/31 21:59:55','12/31 22:00:00','#355c7d'),(1,'会場 +02','12/31 23:59:55','1/1 00:00:00','#117f74'),(0,'観覧者 −03','12/31 18:59:55','12/31 19:00:00','#8065a1')]:
 a.text(-.98,y+.27,name,color=c,weight='bold',fontsize=12)
 a.plot([-.9,.9],[y,y],color=c,lw=2)
 a.scatter([-.85,.85],[y,y],color=c,s=62)
 a.text(-.85,y-.34,before,ha='left',fontsize=12)
 a.text(.85,y-.34,after,ha='right',fontsize=12)
a.text(0,-.82,'5世界秒 = 約0.642実秒（60Hz：38→39 tick）／合成時区の検証',ha='center',color='#35465b',fontsize=12)
d={}
for r in csv.DictReader((B/'cpu-physics/results/pose.csv').open()):
 if r['phase']=='continuous' and r['body']=='1': d.setdefault(r['case'],[]).append((int(r['tick']),float(r['z_mm'])-1600))
for name,c,label in [('existing-finish','#117f74','既存完了許可'),('strict-expiry','#cb6a37','期限打切り'),('reject-post-year','#7b8795','新規開始拒否'),('finish-static','#8065a1','固定物（作用なし）')]:
 x,y=zip(*d[name]);b.plot(x,y,c=c,lw=2.5,label=label)
b.axvline(350,ls='--',c='#25354b');b.text(352,420,'会場の年越し（別の境界配置試験）',fontsize=11,color='#25354b')
b.set_title('独立CPU物理｜期限の違いでも物理結果は消えない',loc='left',fontsize=16,weight='bold')
b.set_xlabel('物理 tick（60 Hz）');b.set_ylabel('家具の実変位 [mm]');b.grid(alpha=.2);b.legend(loc='upper left',frameon=False)
b.text(358,215,'入力停止後も慣性で約7.6 mm動く',fontsize=11,color='#cb6a37')
fig.text(.09,.018,'簡易カプセル＋剛体家具の実計算。予定の意味・実人体・全世界の正式採用とは別。',fontsize=11,color='#4b5c70')
fig.tight_layout(rect=[0,.045,1,1]);fig.savefig(P/'R17-civil-physics.png',dpi=160,bbox_inches='tight')
