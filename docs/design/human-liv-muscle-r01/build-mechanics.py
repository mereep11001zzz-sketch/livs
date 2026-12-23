from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Circle, Polygon, FancyArrowPatch
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
p=Path(__file__).parent
bg='#f5f5f1'; bone='#cfccbb'; muscle='#a34340'; tendon='#d4aa54'; line='#173345'
fig,axs=plt.subplots(2,2,figsize=(13,9),facecolor=bg)
def prep(ax,title,sub):
 ax.set_facecolor(bg);ax.set_xlim(-.3,10.3);ax.set_ylim(-.3,7.5);ax.set_aspect('equal');ax.axis('off')
 ax.text(0,7.2,title,fontsize=16,color=line,weight='bold',va='top')
 ax.text(0,6.55,sub,fontsize=10,color=line,va='top')
def seg(ax,a,b,c,lw=9):ax.plot([a[0],b[0]],[a[1],b[1]],c=c,lw=lw,solid_capstyle='round')
def joint(ax,x,y):ax.add_patch(Circle((x,y),.17,facecolor='white',edgecolor=line,lw=1.5,zorder=5))
def belly(ax,a,b,w):
 a,b=np.array(a),np.array(b); m=(a+b)/2;d=b-a;ang=np.degrees(np.arctan2(d[1],d[0]))
 ax.add_patch(Ellipse(m,np.linalg.norm(d),w,angle=ang,color=muscle,alpha=.88,zorder=4))
def arrow(ax,a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=14,color=line,linewidth=1.4))
def txt(ax,x,y,s):ax.text(x,y,s,fontsize=10,color=line,ha='center')
ax=axs[0,0];prep(ax,'01 肘｜筋腹と腱の連動','同じ骨格で伸展→屈曲・腱経路を保つ')
for x,elbow,hand in [(2.3,(2.3,2.8),(2.3,.8)),(7.3,(7.3,2.8),(9.1,4.0))]:
 sh=(x,5.5);seg(ax,sh,elbow,bone);seg(ax,elbow,hand,bone);joint(ax,*elbow)
 a=(x+.38,5.45);b=(x+.38,3.35);stop=(hand[0]*.3+elbow[0]*.7+.17,hand[1]*.3+elbow[1]*.7)
 seg(ax,a,b,tendon,3);seg(ax,b,stop,tendon,3);belly(ax,(x+.38,5.27),(x+.38,3.51 if x<3 else 4.0),.55 if x<3 else .91)
 txt(ax,x,0.2,'伸展' if x<3 else '屈曲')
arrow(ax,(4.15,3.8),(5.85,3.8))
ax=axs[0,1];prep(ax,'02 膝｜膝蓋骨と伸筋経路','骨の外を通る腱／屈曲時の経路を検査')
for x,ft in [(2.5,(2.5,.8)),(7.2,(9.0,1.9))]:
 hip=(x,5.65);k=(x,2.85);seg(ax,hip,k,bone);seg(ax,k,ft,bone);joint(ax,*k)
 pat=(x-.37,2.92);ax.add_patch(Ellipse(pat,.32,.48,facecolor=bone,edgecolor=line,zorder=6))
 seg(ax,(x-.4,5.5),pat,tendon,4);belly(ax,(x-.42,5.25),(x-.42,3.55),.74)
 stop=(x+(ft[0]-x)*.28-.17,2.85+(ft[1]-2.85)*.28);seg(ax,pat,stop,tendon,4)
 txt(ax,x,0.2,'伸展' if x<3 else '屈曲')
arrow(ax,(4.2,3.8),(5.9,3.8))
ax=axs[1,0];prep(ax,'03 足底｜荷重と支持','筋・アキレス腱・足底腱膜の張力を分ける')
seg(ax,(3,5.7),(3.1,2.3),bone);seg(ax,(3.1,2.3),(2.6,1.4),bone)
seg(ax,(2.6,1.4),(5.0,2.0),bone);seg(ax,(5.0,2.0),(7.6,1.4),bone);joint(ax,3.1,2.3)
belly(ax,(2.35,5.55),(2.4,3.3),.85);seg(ax,(2.4,3.3),(2.6,1.4),tendon,4)
ax.plot([2.6,5.0,7.6],[1.2,1.3,1.2],color=tendon,lw=4)
ax.plot([1.7,8.4],[.9,.9],color=line,lw=1.4)
arrow(ax,(3.8,5.3),(3.8,3.7));arrow(ax,(2.6,.1),(2.6,.85));arrow(ax,(7.6,.1),(7.6,.85))
txt(ax,6,4.2,'荷重は足底へ');txt(ax,6,2.8,'アーチは変形を許す')
ax=axs[1,1];prep(ax,'04 局所成長｜全体を拡大しない','骨・脂肪を固定、筋内の断面分布を比較')
z=np.linspace(1.15,5.67,250);t=(z-z.min())/(z.max()-z.min());w=.6*np.sin(np.pi*t)**.72
for x,scale in [(2.6,1),(7.3,1+.60*np.exp(-((t-.65)/.24)**2))]:
 ax.plot([x,x],[.95,5.85],color=bone,lw=5,zorder=1)
 ax.fill_betweenx(z,x-w*scale,x+w*scale,color=muscle,alpha=.85)
 for y in [2.1,3.3,4.5]:ax.plot([x-1.1,x+1.1],[y,y],color=line,ls=':',lw=1)
 ax.plot([x,x],[.95,1.2],color=tendon,lw=3);ax.plot([x,x],[5.6,5.85],color=tendon,lw=3)
 txt(ax,x,.2,'基準' if x<3 else '局所増量例')
arrow(ax,(4.1,3.8),(5.8,3.8))
fig.suptitle('LIVS｜全身筋腱設計 R01　力の伝達・局所変化の模式図',fontsize=22,color=line,weight='bold')
fig.text(.5,.015,'設計概念図（実寸・筋形状・関節角度・力の値は未検証）　骨＝灰白　筋＝赤　腱・腱膜＝黄',ha='center',fontsize=12,color=line)
fig.tight_layout(rect=[0,.035,1,.94]);fig.savefig(p/'muscle-mechanics-map.png',dpi=170);fig.savefig(p/'muscle-mechanics-map.svg')
