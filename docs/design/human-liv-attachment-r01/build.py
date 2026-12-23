from pathlib import Path
import csv,json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon,Ellipse,FancyBboxPatch
P=Path(__file__).parent
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
with (P/'footprint-refs.tsv').open() as g:
    data={r['id']:float(r['value']) for r in csv.DictReader(g,delimiter='\t')}
# This is an explanatory projection of measured bounding dimensions only.
# Do not construct a human bone or patch from these outlines.
fig,ax=plt.subplots(1,2,figsize=(12,7),facecolor='#f4f3ed')
c='#16394a'; b='#477f93'; g='#c3974b'; r='#a55b4b'
def label(q,x,y,s,sz=12,align='center'): q.text(x,y,s,fontproperties=f,fontsize=sz,ha=align,va='center',color=c)
def arrow(q,a,bp,s,tx,ty):
 q.annotate('',xy=bp,xytext=a,arrowprops=dict(arrowstyle='<->',color=c,lw=1.5));label(q,tx,ty,s,10)
q=ax[0];q.set_xlim(-7,45);q.set_ylim(-13,47);q.set_aspect('equal');q.axis('off')
q.set_title('肩：棘上筋と棘下筋の腱停止面',fontproperties=f,fontsize=17,color=c)
# triangle dimensions 12.6 AP x6.9 ML; trapezoid drawn separately 32.7 x10.2.
w,h=data['FP02'],data['FP01'];q.add_patch(Polygon([[0,28],[w,28],[w*.42,28+h]],closed=True,fc=b,alpha=.85))
arrow(q,(0,25),(w,25),f'{w:g} mm',w/2,22.7);arrow(q,(-2,28),(-2,28+h),f'{h:g} mm',-2,38)
label(q,6.3,42,'棘上筋・三角形状の参考',11)
w,h=data['FP04'],data['FP03'];q.add_patch(Polygon([[0,1],[w,1],[w*.88,1+h],[w*.25,1+h]],fc=g,alpha=.85))
arrow(q,(0,-2),(w,-2),f'{w:g} mm',w/2,-4.2);arrow(q,(w+2,1),(w+2,1+h),f'{h:g} mm',w+2,14)
label(q,16.4,18,'棘下筋・台形状の参考',11)
label(q,13,-10,'前後方向 →　内外側方向 ↑',11)
q=ax[1];q.set_xlim(-18,51);q.set_ylim(-13,63);q.set_aspect('equal');q.axis('off')
q.set_title('股：中殿筋は停止面が2つ',fontproperties=f,fontsize=17,color=c)
# draw local femur axis and two separate dimension references, not physical placement.
q.plot([0,0],[4,48],ls='--',color=c,lw=1.5)
label(q,-4,51,'大腿骨軸',11)
theta=math.radians(data['FP07']);L=data['FP05'];D=data['FP06'];u=np.array([math.sin(theta),math.cos(theta)]);v=np.array([u[1],-u[0]])
a=np.array([3,6]);e=a+L*u
# centerline and a short transverse bar, width is minimum not whole profile.
q.plot([a[0],e[0]],[a[1],e[1]],color=b,lw=6,solid_capstyle='round')
k=(a+e)/2
q.plot([k[0]-v[0]*D/2,k[0]+v[0]*D/2],[k[1]-v[1]*D/2,k[1]+v[1]*D/2],color=g,lw=3)
off=v*4;arrow(q,a+off,e+off,'34.8 mm',32,23)
label(q,29,5,'最小幅 11.2 mm',11);label(q,7,21,'36.8°',10)
d=data['FP08'];q.add_patch(Ellipse((37,46),d,d,fc=r,alpha=.8))
arrow(q,(37-d/2,46),(37+d/2,46),'17 mm',37,57)
label(q,23,-2,'外側面（長さ・角度）',11);label(q,36,35,'後上面（円近似）',11)
label(q,15,-8,'位置関係は模式。面の実測形状でない。',10)
fig.suptitle('筋付着の設計：点ではなく停止面を区別する',fontproperties=f,fontsize=23,y=.96,color=c)
fig.text(.5,.04,'研究平均の寸法を各パネル内の統一尺度で図示。M01/F01の確定寸法や実骨の断面ではない。',fontproperties=f,fontsize=11,ha='center',color='#9b4d25')
fig.subplots_adjust(left=.045,right=.975,bottom=.1,top=.86,wspace=.12)
fig.savefig(P/'footprint-review.png',dpi=150);plt.close(fig)
# Connection schematics (topology not anatomy atlas).
fig,axs=plt.subplots(2,2,figsize=(13,9),facecolor='#f4f3ed')
def flow(q,title,nodes,edges,note):
 q.set_xlim(0,10);q.set_ylim(0,7);q.axis('off');q.set_title(title,fontproperties=f,fontsize=17,color=c)
 for key,(x,y,w,h,t,col) in nodes.items():
  q.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.10',facecolor=col,edgecolor='#41555b',linewidth=1.1))
  q.text(x+w/2,y+h/2,t,fontproperties=f,fontsize=11,ha='center',va='center',color='#20313c')
 for A,B in edges:
  a=nodes[A];b2=nodes[B];aa=np.array([a[0]+a[2]/2,a[1]+a[3]/2]);bb=np.array([b2[0]+b2[2]/2,b2[1]+b2[3]/2]);v=bb-aa
  q.annotate('',xy=bb-.23*v,xytext=aa+.23*v,arrowprops=dict(arrowstyle='->',lw=1.5,color='#4c5d67'))
 q.text(5,.25,note,fontproperties=f,fontsize=10,ha='center',va='center',wrap=True,color='#8a4b2d')
pale='#d2e2e7';sand='#e9d4a2';gray='#e2e2dc';rose='#edc7bb'
flow(axs[0,0],'膝：四頭筋の停止と伝達',{'a':(.3,5,2,1,'大腿直筋',rose),'b':(2.8,5,2,1,'外側広筋',rose),'c':(5.3,5,2,1,'中間広筋',rose),'d':(7.8,5,2,1,'内側広筋',rose),'e':(3.6,3.6,2.8,.9,'四頭筋腱（各層）',sand),'f':(3.8,2.3,2.4,.8,'膝蓋骨',gray),'g':(3.8,1.2,2.4,.7,'膝蓋腱 → 脛骨',sand)},[('a','e'),('b','e'),('c','e'),('d','e'),('e','f'),('f','g')],'外側・中間広筋の腱合流：膝蓋停止から近位 28±5mm（研究値）')
flow(axs[0,1],'足：アキレス腱の3由来',{'a':(.4,5,2.7,1,'腓腹筋内側頭',rose),'b':(3.7,5,2.7,1,'ヒラメ筋',rose),'c':(7,5,2.7,1,'腓腹筋外側頭',rose),'d':(.4,3.2,2.7,.9,'浅い束',sand),'e':(3.7,3.2,2.7,.9,'深い束・内側',sand),'f':(7,3.2,2.7,.9,'深い束・外側',sand),'g':(.4,1.4,2.7,.9,'踵骨隆起下部',gray),'h':(3.7,1.4,2.7,.9,'中央 facet 内側',gray),'i':(7,1.4,2.7,.9,'中央 facet 外側',gray)},[('a','d'),('b','e'),('c','f'),('d','g'),('e','h'),('f','i')],'捻れ・付着を区別。研究の60.77mmは指定2点間距離、腱全長ではない。')
flow(axs[1,0],'指：屈筋腱を分ける',{'a':(.7,5,3,1,'浅指屈筋腱 FDS',rose),'b':(6.3,5,3,1,'深指屈筋腱 FDP',rose),'c':(3,3.3,4,.9,'滑車 A2 / A4・腱鞘',sand),'d':(.7,1.5,3,1,'中節骨へ停止',gray),'e':(6.3,1.5,3,1,'末節骨へ停止',gray)},[('a','c'),('b','c'),('c','d'),('c','e')],'A2＝基節骨、A4＝中節骨。2〜5指の経路は左右別に計測。')
flow(axs[1,1],'顔・体幹：表面へ至る支持',{'a':(.3,5,2.7,1,'骨・深部支持',gray),'b':(3.65,5,2.7,1,'筋／筋膜',rose),'c':(7,5,2.7,1,'脂肪区画',sand),'d':(3.2,3,3.6,1,'隔壁・支持束／滑走',pale),'e':(3.2,1.25,3.6,1,'皮膚・体表',rose)},[('a','d'),('b','d'),('c','d'),('d','e')],'部位ごとに接着と滑走を独立。線図は膜の場所・厚さを確定しない。')
fig.suptitle('骨・筋・腱・支持組織の接続を分離するための模式図',fontproperties=f,fontsize=23,y=.97,color=c)
fig.subplots_adjust(left=.03,right=.97,top=.88,bottom=.04,hspace=.25,wspace=.12)
fig.savefig(P/'connection-review.png',dpi=135);plt.close(fig)
