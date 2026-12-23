from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Polygon, FancyArrowPatch, FancyBboxPatch
import numpy as np
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
p=Path(__file__).parent; bg='#f6f5ef';ink='#183748';purple='#887caf';lung='#c7a4b1'; heart='#ad5c61';liver='#ab805b';gut='#dfb477';kidney='#8e5f54';bone='#c9c2b4'
fig,axs=plt.subplots(1,3,figsize=(15,8.5),facecolor=bg)
def setup(ax,title,sub):
 ax.set_xlim(0,10);ax.set_ylim(0,13);ax.axis('off');ax.set_facecolor(bg);ax.text(.1,12.8,title,fontsize=16,weight='bold',va='top',color=ink);ax.text(.1,12.1,sub,fontsize=10,va='top',color=ink)
def el(ax,x,y,w,h,c,label=None):
 ax.add_patch(Ellipse((x,y),w,h,fc=c,ec=ink,lw=.7))
 if label:ax.text(x,y,label,ha='center',va='center',fontsize=10,color=ink)
def label(ax,x,y,tx,ty,s):
 ax.plot([x,tx],[y,ty],color=ink,lw=.9);ax.text(tx,ty,s,fontsize=9,color=ink,ha='left' if tx>x else 'right',va='center')
def shell(ax):
 ax.add_patch(Polygon([(2.6,11),(7.4,11),(8.1,9.8),(7.3,7.2),(7.4,5.1),(6.7,3),(3.3,3),(2.6,5.1),(2.7,7.2),(1.9,9.8)],closed=True,fc='#e8e3da',ec=bone,lw=1.6))
def arrow(ax,a,b,color=ink):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=13,color=color,lw=1.4))
def box(ax,x,y,w,h,s,c='#dce5e4'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.05,rounding_size=.10',fc=c,ec='white',lw=1))
 ax.text(x+w/2,y+h/2,s,ha='center',va='center',fontsize=10,color=ink)
ax=axs[0];setup(ax,'01 前面の配置','解剖学的右＝画面左')
shell(ax);ax.text(2.0,11.25,'右',fontsize=10,color=ink);ax.text(7.7,11.25,'左',fontsize=10,color=ink)
el(ax,3.65,9.2,2.1,3.0,lung);el(ax,6.35,9.25,2.0,3.0,lung);el(ax,5.45,8.5,1.45,1.9,heart)
ax.plot([5,5,3.9],[11.1,10.15,9.8],c='#677b89',lw=3);ax.plot([5,6.1],[10.15,9.8],c='#677b89',lw=3)
# lobe division concept
ax.plot([2.85,4.45],[9.35,9.35],c='#a57b8e',lw=1.5);ax.plot([3.0,4.33],[8.25,9.6],c='#a57b8e',lw=1.5);ax.plot([5.65,7],[8.9,9.78],c='#a57b8e',lw=1.5)
xx=np.linspace(2.5,7.5,100);yy=7.45+.32*np.sin(np.pi*(xx-2.5)/5);ax.plot(xx,yy,c='#a34340',lw=3)
el(ax,3.8,6.85,2.45,1.25,liver);el(ax,6.25,6.65,1.45,1.5,gut);el(ax,7.05,6.9,.48,.92,purple)
ax.plot([3.17,3.17,6.85,6.85,6.35],[4.15,5.92,5.92,4.1,3.8],c='#a98769',lw=11,solid_capstyle='round',solid_joinstyle='round')
t=np.linspace(0,7*np.pi,600);ax.plot(5.05+1.2*np.sin(t),5.45-.068*t,c=gut,lw=5,solid_capstyle='round')
el(ax,5.1,3.42,1.05,.75,'#c5ab80')
label(ax,3.0,9.4,1.65,10.4,'右肺 3葉');label(ax,6.8,9.4,8.1,10.45,'左肺 2葉');label(ax,5.7,8.4,7.8,8.65,'心臓');label(ax,2.7,7.65,1.45,7.8,'横隔膜')
label(ax,3.2,6.9,1.65,6.2,'肝臓');label(ax,6.6,6.75,8.0,6.75,'胃・脾');label(ax,3.15,5.25,1.6,5.3,'大腸');label(ax,5.5,5.1,7.9,4.8,'小腸');label(ax,5.4,3.45,7.95,3.15,'膀胱')
ax.text(5,1.7,'臓器と管の詳細形状・容積は未確定',ha='center',fontsize=10,color=ink)
ax=axs[1];setup(ax,'02 後面の位置関係','後面：解剖学的右＝画面右')
shell(ax);ax.text(2,11.25,'左',fontsize=10,color=ink);ax.text(7.7,11.25,'右',fontsize=10,color=ink)
for y in np.arange(3.2,11,.48):ax.add_patch(FancyBboxPatch((4.67,y),.66,.39,boxstyle='round,pad=.02',fc=bone,ec='#9d9789',lw=.6))
el(ax,3.45,6.3,1.20,2.0,kidney);el(ax,6.55,6.05,1.2,2.0,kidney)
el(ax,3.45,7.57,.8,.48,'#dfba83');el(ax,6.55,7.30,.8,.48,'#dfba83')
ax.plot([3.8,4.05,4.35,4.68],[5.85,4.7,3.9,3.4],c='#a89469',lw=3)
ax.plot([6.2,5.95,5.65,5.32],[5.6,4.7,3.9,3.4],c='#a89469',lw=3)
el(ax,5,3.33,1.22,.77,'#c5ab80')
ax.add_patch(Ellipse((4.98,7.8),3.5,.55,fc='#e0b87d',ec=ink,lw=.7,alpha=.8))
label(ax,3.2,6.3,1.5,6.65,'左腎');label(ax,6.8,5.9,8.0,6.2,'右腎')
label(ax,3.4,7.6,1.5,7.78,'副腎');label(ax,5.7,7.8,8.15,8.5,'膵臓※')
label(ax,4.0,4.8,1.5,4.7,'尿管');label(ax,5.2,3.32,7.8,3.15,'膀胱')
ax.text(5,1.72,'※膵・脊柱の前後関係は別断面で検証',ha='center',fontsize=10,color=ink)
ax=axs[2];setup(ax,'03 生活と器官の連携','入出力・蓄積・参照状態を分離')
for x,s in [(.1,'食事・飲水'),(3.45,'活動・呼吸'),(6.8,'環境・睡眠')]:box(ax,x,10.8,3.0,.84,s)
for x,s,c in [(.1,'胃腸\n消化・吸収','#e8cba7'),(3.45,'心肺\n酸素と循環','#ddbcc8'),(6.8,'体温・回復\n汗と休息','#c8dadd')]:box(ax,x,8.8,3.0,1.28,s,c);arrow(ax,(x+1.5,10.8),(x+1.5,10.13))
box(ax,1.0,6.45,8.0,1.1,'身体状態：栄養・水分・疲労・代謝・体温','#dce5e4')
for x in [1.6,4.95,8.3]:arrow(ax,(x,8.8),(x,7.6))
box(ax,.25,4.1,4.4,1.45,'腎・排泄\n物質の収支','#e5d3bc');box(ax,5.35,4.1,4.4,1.45,'感覚・欲求・症状\n自律判断と操作','#d9cfe5')
arrow(ax,(3.15,6.45),(2.8,5.6));arrow(ax,(6.85,6.45),(7.2,5.6))
box(ax,.3,2.2,9.4,.95,'共通世界時刻・履歴・保存・LOD','#c8dadd');arrow(ax,(2.8,4.1),(2.8,3.2));arrow(ax,(7.4,4.1),(7.4,3.2))
ax.text(5,1.39,'近傍は詳細、遠方は機能状態を保持',ha='center',fontsize=10,color=ink)
fig.suptitle('LIVS｜主要器官 R01　配置と生命活動の概念図',fontsize=23,weight='bold',color=ink)
fig.text(.5,.025,'設計模式図：人体の実断面・同一3D投影・機能/流量/容積の数値は未検証',ha='center',fontsize=11,color=ink)
fig.tight_layout(rect=[0,.05,1,.94]);fig.savefig(p/'organ-placement-flow.png',dpi=160);fig.savefig(p/'organ-placement-flow.svg')
