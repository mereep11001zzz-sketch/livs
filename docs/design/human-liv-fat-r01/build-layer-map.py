from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Ellipse, FancyArrowPatch
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
p=Path(__file__).parent
bg='#f6f5ef'; ink='#183748'; skin='#b88476'; fat='#e8bc63'; deep='#d49e49'; fascia='#718b9d'; muscle='#aa514d'; internal='#b8b1ca'
fig,axs=plt.subplots(2,2,figsize=(13,9),facecolor=bg)
def setup(ax,title,sub):
 ax.set_facecolor(bg);ax.set_xlim(0,10);ax.set_ylim(0,7.4);ax.axis('off')
 ax.text(.1,7.2,title,fontsize=16,color=ink,weight='bold',va='top')
 ax.text(.1,6.56,sub,fontsize=10,color=ink,va='top')
def box(ax,x,y,w,h,c,s):
 ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='white',lw=.8))
 ax.text(x+w+.2,y+h/2,s,va='center',fontsize=10,color=ink)
def arr(ax,a,b):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color=ink,lw=1.4))
ax=axs[0,0];setup(ax,'01 腹壁の組織層','外側から内側へ（厚みは非実測）')
layers=[(.45,muscle,'腹壁筋'),(.18,fascia,'深筋膜'),(.9,deep,'深層皮下脂肪'),(.16,fascia,'表在筋膜'),(.9,fat,'浅層皮下脂肪'),(.22,skin,'皮膚')]
y=1.3
for h,c,s in layers:box(ax,.5,y,5.5,h,c,s);y+=h
for x in np.linspace(.9,5.6,8):
 ax.plot([x,x+.2],[2.0,3.0],color='#937c66',lw=1.3)
 ax.plot([x+.2,x-.1],[3.1,4.08],color='#937c66',lw=1.3)
ax.text(.5,.6,'線維性隔壁・支持部は場所別に設計',fontsize=10,color=ink)
ax=axs[0,1];setup(ax,'02 皮下と腹腔内の脂肪','同じ総量でも外形の原因を分離')
for x,outer,cavity in [(2.8,1.9,1.07),(7.15,1.65,1.32)]:
 ax.add_patch(Ellipse((x,3.3),outer*2,4.5,fc=fat,ec=skin,lw=2))
 ax.add_patch(Ellipse((x,3.3),cavity*2+.27,3.6 if x<3 else 4.05,fc=muscle,ec=fascia,lw=1))
 ax.add_patch(Ellipse((x,3.3),cavity*2,3.25 if x<3 else 3.8,fc=internal,ec='none'))
 for dx,dy,r in [(-.25,.55,.44),(.38,.3,.36),(.05,-.4,.38)]:ax.add_patch(Ellipse((x+dx,3.3+dy),r*1.6,r,fc='#fff9e9',ec='#8c829d',lw=.7))
 ax.text(x,.72,'皮下を多く' if x<3 else '腹腔内を多く',ha='center',fontsize=12,color=ink)
ax.text(5,.25,'黄：皮下組織　赤：腹壁　紫：腹腔内空間（脂肪含む）　白：臓器概念',ha='center',fontsize=9,color=ink)
ax=axs[1,0];setup(ax,'03 支持・重力・接触','同じ組織量でも外形が変形する仕組み')
for cx,compressed in [(2.5,False),(7.4,True)]:
 ax.add_patch(Rectangle((cx-1.6,4.48),3.2,.34,fc=muscle,ec=ink,lw=.6))
 xs=np.linspace(cx-1.6,cx+1.6,200);t=(xs-cx)/1.6
 low=4.48-(.45+(1-t*t)*(1.25 if not compressed else .55))
 if compressed:
  # Illustrative lateral bulge; not a numerical physical solution.
  xx=xs+(xs-cx)*.20;low=np.maximum(low,3.48)
  ax.add_patch(Polygon(np.column_stack([np.r_[xs[0],xs[-1],xx[::-1]],np.r_[4.48,4.48,low[::-1]]]),closed=True,fc=fat,ec='none'))
  ax.plot(xx,low,color=skin,lw=4);ax.plot([xs[0],xx[0]],[4.48,low[0]],color=skin,lw=4);ax.plot([xs[-1],xx[-1]],[4.48,low[-1]],color=skin,lw=4)
 else:
  ax.fill_between(xs,low,4.48,color=fat);ax.plot(xs,low,color=skin,lw=4)
 for xx in np.linspace(cx-1.35,cx+1.35,6):
  yy=np.interp(xx,xs,low);ax.plot([xx,xx],[4.48,yy],color=fascia,lw=1.5)
 if compressed:
  ax.plot([cx-1.85,cx+1.85],[3.36,3.36],color=ink,lw=7)
  arr(ax,(cx,2.65),(cx,3.35))
 else:arr(ax,(cx,2.65),(cx,1.65))
 ax.text(cx,.8,'重力による変位' if not compressed else '接触で圧縮・横へ移動',ha='center',fontsize=11,color=ink)
ax.text(5,.2,'形の概念図：2D面積や体積保存を証明するものではない',ha='center',fontsize=9,color=ink)
ax=axs[1,1];setup(ax,'04 総量を固定して配分を変える','任意100単位の配分例（人体の測定値ではない）')
cols=['#b57b7e','#dfac50','#79a9b1','#7c8eb3','#b8b1ca']
labels=['頭頸・上肢','体幹皮下','殿・下肢','その他皮下','体内区画']
vals=[[15,35,30,10,10],[15,50,15,10,10],[15,15,50,10,10]]
for y,v,name in [(4.8,vals[0],'基準'),(3.65,vals[1],'体幹優先'),(2.5,vals[2],'下肢優先')]:
 off=2.25
 ax.text(.2,y+.27,name,fontsize=11,color=ink,va='center')
 for c,n in zip(cols,v):
  w=n*.073;ax.add_patch(Rectangle((off,y),w,.52,fc=c,ec='white'));
  ax.text(off+w/2,y+.26,str(n),ha='center',va='center',fontsize=9,color=ink);off+=w
for i,(c,l) in enumerate(zip(cols,labels)):
 x=.25+(i%3)*3.15;y=1.25-(i//3)*.52;ax.add_patch(Rectangle((x,y),.25,.25,fc=c));ax.text(x+.38,y+.13,l,fontsize=9,color=ink,va='center')
fig.suptitle('LIVS｜脂肪・支持組織 R01　区画と変形の設計模式図',fontsize=22,weight='bold',color=ink)
fig.text(.5,.012,'設計概念図：解剖学的に正確な断面・材料定数・実寸・物理演算は未検証',ha='center',color=ink,fontsize=11)
fig.tight_layout(rect=[0,.04,1,.94]);fig.savefig(p/'fat-support-map.png',dpi=170);fig.savefig(p/'fat-support-map.svg')
