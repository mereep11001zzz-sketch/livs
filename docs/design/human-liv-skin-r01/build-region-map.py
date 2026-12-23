from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Polygon, Rectangle
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
p=Path(__file__).parent; ink='#193749';bg='#f6f5ef'; c='#d8c2b4';outline='#8b7569'
fig,axs=plt.subplots(1,2,figsize=(12,10),facecolor=bg)
def body(ax,back):
 ax.set_aspect('equal');ax.set_xlim(-4,4);ax.set_ylim(-.3,11.2);ax.axis('off');ax.set_facecolor(bg)
 ax.add_patch(Ellipse((0,9.85),1.48,1.8,fc=c,ec=outline,lw=1.4))
 for side in [-1,1]:
  ax.add_patch(Ellipse((side*.77,9.8),.2,.42,fc=c,ec=outline,lw=1.0))
  pts=[(.35,8.65),(1.3,8.55),(1.62,8.2),(1.93,6.65),(2.25,5.35),(2.14,4.8),(1.81,4.7),(1.58,5.15),(1.45,6.45),(1.18,7.15)]
  ax.add_patch(Polygon([(side*x,y) for x,y in pts],closed=True,fc=c,ec=outline,lw=1.4))
  pts=[(.06,4.65),(.98,4.8),(1.15,3.74),(.88,2.55),(.91,1.55),(.73,.53),(1.04,.22),(.84,.07),(.24,.07),(.12,.35),(.38,2.1),(.22,3.4)]
  ax.add_patch(Polygon([(side*x,y) for x,y in pts],closed=True,fc=c,ec=outline,lw=1.4))
 ax.add_patch(Polygon([(-.39,9),(.39,9),(.48,8.67),(1.21,8.52),(1.35,7.92),(.85,7.1),(.71,6.27),(1.08,5.65),(1.04,4.75),(0,4.45),(-1.04,4.75),(-1.08,5.65),(-.71,6.27),(-.85,7.1),(-1.35,7.92),(-1.21,8.52),(-.48,8.67)],closed=True,fc=c,ec=outline,lw=1.4))
 # generic neutral coverage where body regions not shown individually in this concept diagram
 ax.add_patch(Polygon([(-1.04,5.63),(1.04,5.63),(1.04,4.75),(0,4.45),(-1.04,4.75)],closed=True,fc='#a8b4bb',ec=outline,lw=.5))
 if back:ax.plot([0,0],[8.55,5.7],c=outline,lw=.9)
 else:
  ax.plot([-.3,.3],[10.0,10.0],c=outline,lw=.8,marker='.',ms=2);ax.plot([-.22,.22],[9.52,9.52],c=outline,lw=.8)
 ax.text(0,10.98,'背面・部位索引' if back else '正面・部位索引',ha='center',fontsize=15,weight='bold',color=ink)
def lab(ax,x,y,tx,ty,s):
 ax.plot([x,tx],[y,ty],color='#5c8190',lw=1)
 ax.scatter([x],[y],s=24,color='#45697b',zorder=5)
 ax.text(tx+(0.06 if tx>0 else -.06),ty,s,ha='left' if tx>0 else 'right',va='center',color=ink,fontsize=9)
ax=axs[0];body(ax,False)
for z in [(0,10.1,-2.12,10.25,'SK01–11 頭・顔'),(.77,9.8,2.04,10.35,'SK12 耳介'),(.2,8.82,-2.15,9.1,'SK13 前頸'),(1.1,8.45,2.25,9,'SK15 肩'),(.5,8.0,-2.19,8.15,'SK16 胸壁'),(1.1,7.7,2.3,7.95,'SK17 腋窩'),(.55,6.9,-2.25,7.05,'SK18–19 腹部'),(.85,6.5,2.3,6.65,'SK20 側腹'),(-1.7,7,-2.3,6.0,'SK23 上腕前'),(1.66,6.57,2.34,5.85,'SK25 肘前'),(-1.9,5.8,-2.38,5.15,'SK27 前腕掌側'),(2.03,4.95,2.30,4.65,'SK30–32 指・掌'),(-.77,3.8,-2.35,4.13,'SK34 大腿前'),(.29,3.5,2.25,3.85,'SK35 大腿内'),(-.70,2.55,-2.3,2.9,'SK37 膝前'),(.7,1.8,2.3,2.1,'SK39 下腿'),(-.5,.6,-2.28,1.25,'SK40 足首'),(.65,.2,2.25,.65,'SK41–45 足・爪')]:lab(ax,*z)
ax=axs[1];body(ax,True)
for z in [(0,10,-2.12,10.4,'SK01 頭皮'),(.1,8.85,2.03,9.4,'SK14 後頸'),(.4,8.0,-2.25,8.3,'SK21 背上部'),(.1,6.5,-2.25,7.0,'SK22 背下部'),(1.6,7.3,2.3,7.66,'SK24 上腕後'),(1.71,6.6,2.34,6.4,'SK26 肘後'),(-1.96,5.75,-2.32,5.55,'SK28 前腕背側'),(2.0,4.97,2.34,5.05,'SK29 手背'),(.47,5.15,-2.27,4.7,'SK33 腰・殿'),(.75,3.65,2.3,3.9,'SK36 大腿後'),(-.65,2.54,-2.28,2.9,'SK38 膝裏'),(.65,1.7,2.3,2.1,'SK39 下腿'),(-.49,.45,-2.17,1.1,'SK43 踵'),(.48,.1,2.3,.55,'SK42 足底※')]:lab(ax,*z)
fig.suptitle('LIVS｜全身皮膚の部位台帳　45領域の索引模式',fontsize=21,weight='bold',color=ink)
fig.text(.5,.026,'正背面の共通索引（男女独立の実寸・境界・側面/足底/手掌拡大は未確定）　※足底は別図で確認',ha='center',fontsize=10,color=ink)
fig.tight_layout(rect=[0,.05,1,.95]);fig.savefig(p/'skin-region-map.png',dpi=175);fig.savefig(p/'skin-region-map.svg')
