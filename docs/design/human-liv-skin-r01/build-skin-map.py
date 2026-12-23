from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Ellipse, FancyArrowPatch
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
p=Path(__file__).parent
bg='#f6f5ef';ink='#183748'; horn='#e6c3a0'; epi='#bd8a75'; der='#dba698';fat='#e6be68';fascia='#728e9d'; muscle='#aa514d'
fig,axs=plt.subplots(2,2,figsize=(13,9),facecolor=bg)
def setup(ax,title,sub):
 ax.set_facecolor(bg);ax.set_xlim(0,10);ax.set_ylim(0,7.4);ax.axis('off')
 ax.text(.1,7.2,title,fontsize=16,color=ink,weight='bold',va='top');ax.text(.1,6.55,sub,fontsize=10,color=ink,va='top')
def box(ax,x,y,w,h,c,s,fontsize=10):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.04,rounding_size=.08',fc=c,ec='white'))
 ax.text(x+w/2,y+h/2,s,ha='center',va='center',fontsize=fontsize,color=ink)
def arr(ax,a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color=ink,lw=1.4))
ax=axs[0,0];setup(ax,'01 皮膚の層と付属器','有毛皮膚・掌/足底の無毛皮膚は別設計')
for x,thick in [(.4,False),(5.25,True)]:
 w=4.25;y=1.1
 for h,c,s in [(1.05,fat,'皮下組織（脂肪資料）'),(1.55,der,'真皮'),(.35,epi,'表皮（角層以外）'),(.7 if thick else .18,horn,'角層')]:
  ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='white'))
  ax.text(x+w*.64,y+h/2,s,ha='center',va='center',fontsize=9,color=ink)
  y+=h
 if not thick:
  ax.plot([x+.9,x+.8,x+1.0],[y+.65,3.85,2.55],color='#674c41',lw=3)
  ax.add_patch(Ellipse((x+1.0,2.65),.35,.65,fc='#9a665b',ec=ink))
  ax.text(x+.65,1.78,'毛包',fontsize=9,color=ink)
 # sweat gland duct to surface
 tt=np.linspace(0,4*np.pi,100);ax.plot(x+.45+.17*np.cos(tt),2.25+.14*np.sin(tt),color='#667f95',lw=1.6)
 ax.plot([x+.45,x+.45],[2.38,y],color='#667f95',lw=1.5);ax.text(x+.1,1.48,'汗腺',fontsize=9,color=ink)
 ax.text(x+w/2,.62,'一般の有毛皮膚' if not thick else '掌・足底（毛包なし）',ha='center',fontsize=10,color=ink)
ax=axs[0,1];setup(ax,'02 関節で変わる皮膚の折れ','屈曲の内側と外側を個別に観測')
xs=np.linspace(0,1,300)
for x,bending in [(2.35,False),(7.1,True)]:
 if not bending:
  ax.plot([x,x],[1.3,5.8],color='#d0ccbb',lw=14,solid_capstyle='round')
  ax.plot([x-.45,x-.45],[1.3,5.8],color=epi,lw=4);ax.plot([x+.45,x+.45],[1.3,5.8],color=epi,lw=4)
 else:
  ax.plot([x-1.8,x,x+1.75],[5.55,3.05,5.55],color='#d0ccbb',lw=14,solid_capstyle='round')
  ax.plot([x-2.03,x-.32,x+2.02],[5.2,2.62,5.2],color=epi,lw=4,solid_capstyle='round')
  ax.plot([x-1.5,x-.26,x,x+.25,x+1.48],[5.9,3.8,3.75,3.8,5.9],color=epi,lw=4,solid_capstyle='round')
  for off in [-.3,0,.3]:ax.plot([x+off-.15,x+off+.15],[3.86,4.04],color='#936c60',lw=1)
  ax.text(x,2.05,'外側：伸張',fontsize=10,ha='center',color=ink)
  ax.text(x,4.52,'内側：圧縮',fontsize=10,ha='center',color=ink)
 ax.text(x,.65,'伸展' if not bending else '屈曲',ha='center',fontsize=11,color=ink)
arr(ax,(4.0,3.45),(5.08,3.45))
ax=axs[1,0];setup(ax,'03 材質ノード｜入力を分ける','照明や影を肌色に焼き込まない')
pairs=[('色素・血色・局所履歴','ベース色'),('水分・汗・皮脂','粗さ・表面反射'),('部位・皮溝・毛穴','細部法線'),('層厚・光学特性','内部散乱'),('支持・接触・姿勢','体表変形・しわ')]
for i,(a,b) in enumerate(pairs):
 y=5.45-i*1.0;box(ax,.15,y,3.1,.62,'#dce5e4',a,9);arr(ax,(3.27,y+.31),(3.75,y+.31));box(ax,3.82,y,2.6,.62,'#e9d4ca',b,9);arr(ax,(6.45,y+.31),(7.08,3.69))
box(ax,7.1,2.83,2.65,1.72,'#c6d7df','独自エンジン\n照明・材質\n＋体表',10)
ax.text(.2,.25,'Blenderと実ゲームで光の比較を行う。係数・方式は未採用。',fontsize=9,color=ink)
ax=axs[1,1];setup(ax,'04 変形の尺度とLOD','大きな外形／しわ／微細な質感を分離')
for i,(title,desc) in enumerate([('低周波','骨・筋・脂肪から体表'),('中周波','局所折れ・表情・関節'),('高周波','毛穴・皮溝・小さな光沢')]):
 y=5.3-i*1.65;x=np.linspace(.5,5,400);t=(x-.5)/4.5
 v=y+.30*np.sin(2*np.pi*t) if i==0 else y+.16*np.sin(2*np.pi*6*t) if i==1 else y+.055*np.sin(2*np.pi*42*t)
 ax.fill_between(x,v,y-.45,color=epi,alpha=.8);ax.plot(x,v,color=ink,lw=1.4)
 ax.text(5.35,y+.08,title,fontsize=11,weight='bold',color=ink)
 ax.text(5.35,y-.28,desc,fontsize=9,color=ink)
ax.text(.5,.2,'遠景では高周波から省略。個体と体表の大形状を保持。',fontsize=10,color=ink)
fig.suptitle('LIVS｜皮膚 R01　層・力学・材質の設計模式図',fontsize=22,weight='bold',color=ink)
fig.text(.5,.015,'概念図：厚さ・材質定数・変形量・シェーダ実装は未検証',ha='center',fontsize=11,color=ink)
fig.tight_layout(rect=[0,.035,1,.94]);fig.savefig(p/'skin-design-map.png',dpi=170);fig.savefig(p/'skin-design-map.svg')
