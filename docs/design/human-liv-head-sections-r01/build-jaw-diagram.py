# A geometric motion illustration, NOT a medical model, measurement or fitted motion.
from pathlib import Path
import csv, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon,Ellipse,FancyArrowPatch
p=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
navy='#163543'; teal='#078b85'; orange='#c56832'; gray='#819298'; bg='#f4f7f7'
plt.rcParams['svg.fonttype']='path'
fig=plt.figure(figsize=(13,7.6),facecolor=bg)
fig.text(.04,.947,'LIVS  /  顎関節・下顎運動の共通設計模式',fontproperties=font,fontsize=22,color=navy)
fig.text(.04,.905,'頭蓋を固定し、下顎は一つの剛体として回転＋前下方滑走。数値は図示用の無次元例。',fontproperties=font,fontsize=12,color=navy)
# x: anterior left (in figure), y: up. A fixed articular contour, with condyle represented by a point/circle.
shape=np.array([(1.1,-.12),(.82,-.13),(.68,-.6),(.54,-1.0),(-.2,-1.38),(-1.37,-1.52),(-1.65,-1.30),(-1.58,-.98),(-1.19,-.94),(-.25,-.94),(.25,-.63),(.43,-.22)])
pivot=np.array([.92,-.08])
states=[('閉口',0,0,0),('開口途中',11,-.23,-.12),('大きく開口',22,-.51,-.27),('閉口へ復帰',0,0,0)]
# positive counterclockwise rotates anterior negative X downward.
def moved(q,angle,dx,dy):
 t=math.radians(angle);r=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
 return (q-pivot)@r.T+pivot+np.array([dx,dy])
for i,(name,ang,dx,dy) in enumerate(states):
 ax=fig.add_axes([.04+i*.237,.305,.23,.52]);ax.set_xlim(-2,1.55);ax.set_ylim(-2.6,.85);ax.set_aspect('equal');ax.axis('off')
 # static temporal joint surface from rear fossa to anterior eminence
 ax.add_patch(Polygon([(-.25,-.26),(.26,-.19),(.5,-.02),(.7,.12),(.88,.20),(1.15,.21),(1.38,.08),(1.38,.77),(-.25,.77)],closed=True,facecolor='#e9dcc4',edgecolor=navy,lw=1.2))
 ax.plot([.41,.69,.92],[-.35,-.20,-.08],color=gray,ls='--',lw=1)
 ax.add_patch(Ellipse((1.40,-.04),.22,.32,fc='white',ec=navy,lw=1))
 ax.text(1.39,-.29,'耳道',ha='center',fontproperties=font,fontsize=7,color=gray)
 # upper jaw and teeth, always fixed
 ax.add_patch(Polygon([(-1.7,-.58),(-.5,-.58),(-.38,-.86),(-1.65,-.86)],closed=True,facecolor='#e9dcc4',edgecolor=navy,lw=1.1))
 for x in np.linspace(-1.57,-.57,7):
  ax.add_patch(Polygon([(x,-.86),(x+.11,-.86),(x+.12,-.92),(x+.02,-.92)],fc='white',ec=navy,lw=.5))
 mp=moved(shape,ang,dx,dy)
 ax.add_patch(Polygon(mp,closed=True,facecolor='#e9dcc4',edgecolor=navy,lw=1.5))
 for x in np.linspace(-1.55,-.54,7):
  q=moved(np.array([(x,-.98),(x+.11,-.98),(x+.12,-.92),(x+.02,-.92)]),ang,dx,dy)
  ax.add_patch(Polygon(q,fc='white',ec=navy,lw=.5))
 new=pivot+np.array([dx,dy])
 ax.add_patch(Ellipse(new,.35,.25,angle=ang,fc='#e9dcc4',ec=navy,lw=1.2,zorder=4))
 ax.add_patch(Ellipse((new[0]-.025,new[1]+.2),.36,.10,angle=ang-18,fc=teal,ec=navy,lw=.7,zorder=5))
 ax.scatter([new[0]],[new[1]],s=25,c=orange,zorder=6)
 if i in [1,2]:
  ax.add_patch(FancyArrowPatch(pivot,new,arrowstyle='-|>',mutation_scale=12,color=orange,lw=1.4))
  ax.add_patch(FancyArrowPatch((-.8,-1.53),(-.65,-2.02 if i==2 else -1.78),connectionstyle='arc3,rad=-.25',arrowstyle='-|>',mutation_scale=12,color=teal,lw=1.3))
 ax.set_title(name,fontproperties=font,fontsize=13,color=navy)
 ax.text(-1.95,-2.45,'前 ←',fontproperties=font,fontsize=9,color=gray)
fig.text(.04,.25,'橙＝下顎頭の位置・移動　　青緑＝関節円板と開口方向　　薄茶＝骨　　白＝歯・耳道の模式',fontproperties=font,fontsize=10,color=navy)
fig.text(.04,.18,'✓ 頭蓋・上顎は固定。下顎頭と円板は関節面に沿う。左右の関節を単一の下顎剛体で整合させる。',fontproperties=font,fontsize=10,color=navy)
fig.text(.04,.13,'✓ 回転と滑走の割合・経路は個体・動作・接触によって変わる。ここでの見かけ角度・距離は採用値ではない。',fontproperties=font,fontsize=10,color=navy)
fig.text(.04,.08,'× 固定ヒンジだけ／歯の貫通／円板と骨端の離開／口角のみ変形して顎が動かない状態は不合格。',fontproperties=font,fontsize=10,color=orange)
fig.savefig(p/'jaw-motion-map.png',dpi=150,facecolor=bg);fig.savefig(p/'jaw-motion-map.svg',facecolor=bg)
with (p/'jaw-demo-states.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['state','illustration_angle_degrees','figure_translation_x','figure_translation_y','unit','status'])
 for n,a,x,y in states:w.writerow([n,a,x,y,'fictional diagram units','ILLUSTRATION_ONLY'])
