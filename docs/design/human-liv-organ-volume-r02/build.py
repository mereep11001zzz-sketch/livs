from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
P=Path(__file__).parent
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def read(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
V=read('volume-references.tsv');D=read('dynamic-references.tsv')
c='#173b4b';blue='#397e92';orange='#bc7952';gray='#445b62'
fig,axs=plt.subplots(1,3,figsize=(15,5.6),facecolor='#f4f3ed')
for ax,orgs,title in zip(axs,[['肝臓'],['膵臓','脾臓','両腎'],['副腎左右合計']],['肝臓','膵臓・脾臓・両腎','副腎（左右合計）']):
 for k,org in enumerate(orgs):
  for j,group in enumerate(['M','F']):
   r=next(x for x in V if x['source']=='J26' and x['item']==org and x['group']==group)
   x=float(r['value_ml']);lo=float(r['p10_ml']);hi=float(r['p90_ml']);y=k*2+.23*(-1 if j==0 else 1)
   color=blue if j==0 else orange
   ax.errorbar(x,y,xerr=[[x-lo],[hi-x]],fmt='o',color=color,capsize=5,markersize=7,lw=2)
   ax.annotate(f'{x:g}',(x,y),xytext=(0,-17 if j==1 else 10),textcoords='offset points',ha='center',fontsize=10,color=color)
   other=[a for a in V if a['source']=='TW16' and a['item']==org and a['group']==group]
   if other:ax.scatter(float(other[0]['value_ml']),y,marker='D',facecolor='none',edgecolor=color,s=50,lw=1.4)
 ax.set_yticks([2*k for k in range(len(orgs))],orgs,fontproperties=f,fontsize=12)
 ax.set_ylim(-.75,(len(orgs)-1)*2+.75);ax.invert_yaxis();ax.grid(axis='x',alpha=.25)
 ax.set_title(title,fontproperties=f,fontsize=16,color=c)
 ax.set_xlabel('容積 (mL)',fontproperties=f)
fig.suptitle('実人体の臓器容積｜左右・個体差・対象集団を分けて参照',fontproperties=f,fontsize=23,color=c,y=.97)
fig.text(.5,.10,'青：男性　橙：女性　● 日本の臨床CT P50 / 線 P10〜P90　◇ 台湾のMRI群平均（比較可の項目のみ）',fontproperties=f,ha='center',fontsize=12,color=c)
fig.text(.5,.045,'資料間の測定方法・年齢・体型は異なる。臨床的正常範囲、ヒトリヴ実寸・採用値ではない。',fontproperties=f,ha='center',fontsize=11,color='#9c4e26')
fig.subplots_adjust(left=.12,right=.96,top=.78,bottom=.25,wspace=.66)
fig.savefig(P/'volume-review.png',dpi=130);plt.close(fig)
# Exact CT source five vertebral range intervals, ordinal levels only.
fig,axs=plt.subplots(1,2,figsize=(13,6.7),facecolor='#f4f3ed')
ax=axs[0];levels=['T11','T12','L1','L2','L3','L4','L5'];mapping={v:i for i,v in enumerate(levels)}
ranges=[('腹腔動脈',0,2.5),('上腸間膜動脈',1,3),('腎動脈',1,3),('下腸間膜動脈',3,5),('大動脈分岐',4,6),('下大静脈形成',4,6),('腎上極',0,3.8)]
for y,(nm,start,end) in enumerate(ranges):
 ax.plot([start,end],[y,y],color=blue,lw=5,solid_capstyle='round');ax.scatter([start,end],[y,y],c=blue,s=28)
ax.set_xticks(range(len(levels)),levels);ax.set_yticks(range(len(ranges)),[r[0] for r in ranges],fontproperties=f,fontsize=10);ax.invert_yaxis();ax.grid(axis='x',alpha=.3);ax.set_xlim(-.4,6.5);ax.set_title('椎体レベルの観測範囲',fontproperties=f,fontsize=17,color=c)
ax.set_xlabel('ここは順序軸（mmではない）',fontproperties=f,fontsize=10)
ax=axs[1];motion=[x for x in D if x['source']=='CT07']
y=np.arange(len(motion));ax.barh(y-.16,[float(r['value_A']) for r in motion],height=.3,color=blue);ax.barh(y+.16,[float(r['value_B']) for r in motion],height=.3,color=orange)
ax.set_yticks(y,['肝ドーム','肝下端','膵頭','膵尾','腎A','腎B','脾臓','腹腔動脈軸'],fontproperties=f,fontsize=10);ax.invert_yaxis();ax.set_xlabel('自然呼吸中の移動 (mm)',fontproperties=f,fontsize=10);ax.set_title('臓器は呼吸・姿勢で位置が変わる',fontproperties=f,fontsize=16,color=c);ax.grid(axis='x',alpha=.3)
fig.suptitle('内臓配置は外見の比例寸法や固定座標とは別',fontproperties=f,fontsize=21,color=c,y=.95)
fig.text(.5,.09,'左：成人100例CTの観測　右：ボランティア9名の4D CT（青：仰臥位／橙：腹臥位）',fontproperties=f,fontsize=11,ha='center',color=c)
fig.text(.5,.05,'椎体・肋骨を個体別に出力し、位置・支持・呼吸変形を比較する。腎A/Bの左右対応は未確認。',fontproperties=f,fontsize=10,ha='center',color='#9c4e26')
fig.subplots_adjust(left=.16,right=.97,top=.79,bottom=.23,wspace=.45)
fig.savefig(P/'position-review.png',dpi=150);plt.close(fig)
from matplotlib.patches import Ellipse,FancyBboxPatch
fig,axs=plt.subplots(1,2,figsize=(13,6.8),facecolor='#f4f3ed')
def text(q,x,y,t,sz=11,col=c):q.text(x,y,t,ha='center',va='center',fontproperties=f,fontsize=sz,color=col)
def cell(q,x,y,w,h,t,color,fs=11):
 q.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.04,rounding_size=0.17',fc=color,ec='#50616a',lw=1.2))
 text(q,x,y,t,fs)
def rings(q,title):
 q.set_xlim(-6,6);q.set_ylim(-4.7,5);q.set_aspect('equal');q.axis('off');q.set_title(title,fontproperties=f,fontsize=17,color=c)
 for width,height,col in [(10.8,8.2,'#d99b82'),(10.5,7.9,'#edce89'),(9.5,7.1,'#b66e69'),(8.8,6.45,'#f9f7ed')]:
  q.add_patch(Ellipse((0,0),width,height,fc=col,ec='#53616b',lw=1))
 text(q,0,4.55,'前方（Y+）',11);text(q,0,-4.45,'後方',11)
 text(q,-5.65,0,'右',12);text(q,5.65,0,'左',12)
 text(q,0,-2.7,'脊柱',10)
 q.add_patch(Ellipse((0,-2.28),1.0,.55,fc='#d5d4c6',ec='#53616b'))
# Looking from below, patient's R appears left of image; not anatomical 3D contours.
q=axs[0];rings(q,'胸部｜左右胸膜腔・縦隔を分ける')
cell(q,-2.35,.1,3.0,3.2,'右肺\nOR09','#c5dfe5',13)
cell(q,2.65,.1,2.55,3.2,'左肺\nOR10','#c5dfe5',13)
cell(q,.35,.75,1.2,1.9,'心臓\nOR13','#e5a7a3',10)
q.add_patch(Ellipse((.35,.75),1.45,2.14,fill=False,ec='#62838d',ls='--',lw=1.5))
cell(q,.1,-1.4,.85,.65,'食道','#e5d8ba',9)
cell(q,1.15,-1.8,.85,.55,'大動脈','#d5a095',9)
text(q,0,2.78,'胸骨・胸壁',10)
for x in [-4.65,-4.45,4.45,4.65]:
 q.add_patch(Ellipse((x,0),.32,1.0,fc='#ecebe1',ec='#53616b'))
q=axs[1];rings(q,'上腹部｜胃後方・後腹膜を分ける')
cell(q,-2.55,1.45,2.6,1.3,'肝臓\nOR26','#d5a095')
cell(q,1.6,1.65,2.4,.95,'胃 OR18','#e6c2a1')
cell(q,3.6,.33,1.0,1.25,'脾臓','#bdacb6',9)
cell(q,.4,.3,3.25,.62,'膵 OR28（胃後方）','#dcbf80',10)
cell(q,-2.05,-1.4,1.5,1.15,'右腎','#c9b8a5',10);cell(q,2.1,-1.4,1.5,1.15,'左腎','#c9b8a5',10)
for x in [-2.05,2.1]:
 q.add_patch(Ellipse((x,-1.4),1.95,1.6,fill=False,ec='#62838d',ls='--',lw=1.5))
cell(q,-.48,-1.05,.68,.53,'IVC','#a9c4d5',9);cell(q,.42,-1.1,.68,.53,'Ao','#d5a095',9)
text(q,0,-3.2,'左右の腎周囲筋膜は独立支持',9)
fig.suptitle('体幹の断面配置を決めるための区画・前後関係（模式）',fontproperties=f,fontsize=21,y=.97,color=c)
fig.text(.5,.11,'皮膚＝薄赤　皮下脂肪＝黄　筋／体壁＝濃赤　破線＝支持膜の例。個々の器官形・位置・厚さの確定図ではない。',fontproperties=f,fontsize=10,ha='center',color=c)
fig.text(.5,.055,'同じ断面に全器官が現れることを意味しない。実際の椎体基準の連続切片・縦断から区画を確定する。',fontproperties=f,fontsize=10,ha='center',color='#9c4e26')
fig.subplots_adjust(left=.015,right=.985,top=.85,bottom=.16,wspace=.07)
fig.savefig(P/'section-domains.png',dpi=145);plt.close(fig)
