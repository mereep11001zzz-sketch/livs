import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch,Ellipse,Polygon
from matplotlib.font_manager import FontProperties
from pathlib import Path
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
p=Path(__file__).parent;bg='#f6f5ef';ink='#183748';blue='#aac7dd';red='#dfb0ae';purple='#dacbe6';green='#cadfd6'
fig,axs=plt.subplots(1,2,figsize=(15,8.5),facecolor=bg)
def setup(ax,title,sub):
 ax.set_xlim(0,10);ax.set_ylim(0,12);ax.axis('off');ax.set_facecolor(bg);ax.text(.2,11.8,title,fontsize=18,color=ink,weight='bold',va='top');ax.text(.2,10.95,sub,fontsize=11,color=ink,va='top')
def box(ax,x,y,w,h,label,c):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.05,rounding_size=.12',fc=c,ec='white',lw=1));ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=12,color=ink)
def arr(ax,a,b,c=ink,rad=0):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color=c,lw=1.7,connectionstyle=f'arc3,rad={rad}'))
ax=axs[0];setup(ax,'01 循環の閉路','動静脈の定義と酸素化の状態を分ける')
box(ax,3.15,9.1,3.7,.85,'肺：ガス交換',green)
box(ax,.5,7.25,3.5,.9,'肺動脈',blue);box(ax,6,7.25,3.5,.9,'肺静脈',red)
box(ax,.5,5.65,3.5,.9,'右室',blue);box(ax,6,5.65,3.5,.9,'左房',red)
box(ax,.5,4.0,3.5,.9,'右房',blue);box(ax,6,4.0,3.5,.9,'左室',red)
box(ax,.5,2.35,3.5,.9,'大静脈',blue);box(ax,6,2.35,3.5,.9,'大動脈',red)
box(ax,2.9,.55,4.2,.95,'組織・器官／冠循環',green)
for a,b in [((2.25,4.9),(2.25,5.6)),((2.25,6.55),(2.25,7.2)),((3.25,8.15),(4.2,9.05)),((4.25,1.5),(2.25,2.32)),((2.25,3.25),(2.25,3.95))]:arr(ax,a,b,'#3c7192')
for a,b in [((6,9.05),(7.75,8.15)),((7.75,7.2),(7.75,6.58)),((7.75,5.6),(7.75,4.93)),((7.75,3.95),(7.75,3.28)),((7.75,2.32),(5.8,1.54))]:arr(ax,a,b,'#ac5252')
ax.text(5,10.05,'肺循環',ha='center',fontsize=11,color=ink)
ax.text(5,.04,'器官R01のポートに接続。流量・圧・酸素値は未計測。',ha='center',fontsize=9,color=ink)
ax=axs[1];setup(ax,'02 感覚と運動のフィードバック','知覚・判断・指令・物理結果を分ける')
for x,label in [(.15,'視覚・聴覚'),(3.45,'触覚・温度'),(6.75,'前庭・固有感覚')]:box(ax,x,9.35,3.1,1.0,label,purple);arr(ax,(x+1.55,9.32),(5,8.37))
box(ax,2.0,7.15,6,1.15,'感覚統合・個体の知識/状態',purple)
arr(ax,(5,7.1),(5,6.47))
box(ax,2,5.25,6,1.15,'意図・自律判断・技能・運動指令',green);arr(ax,(5,5.2),(5,4.57))
box(ax,2,3.35,6,1.15,'神経・筋骨格・ボーン制御',red);arr(ax,(5,3.3),(5,2.67))
box(ax,2,1.45,6,1.15,'接触・荷重・姿勢・運動結果',blue)
arr(ax,(8.05,2.0),(9.52,2.0));ax.plot([9.52,9.52],[2,8.9],color=ink,lw=1.6);arr(ax,(9.52,8.9),(8.3,9.30))
ax.text(5,.6,'同じ身体ルールを自律リヴ・プレイヤーに適用',ha='center',fontsize=10,color=ink)
fig.suptitle('LIVS｜血管・神経・感覚　接続と機能の模式図 R01',fontsize=22,weight='bold',color=ink);fig.text(.5,.02,'設計概念図。実際の臓器形状・血管走行・神経支配・物理計算は未検証。',fontsize=11,color=ink,ha='center')
fig.tight_layout(rect=[0,.045,1,.94]);fig.savefig(p/'circulation-neural-map.png',dpi=160);fig.savefig(p/'circulation-neural-map.svg')
