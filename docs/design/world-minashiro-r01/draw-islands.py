from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
rep=json.load(open(P/'island-review.json'));nat=json.load(open(P/'nature-review.json'));p=np.load(P/'island-patch.npz');y0,y1,x0,x1=map(int,p['crop']);sl=np.s_[y0:y1,x0:x1];old_a=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index'][sl];a=p['territorial_index'];H,W=1500,3000
fm.fontManager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if hasattr(fm.fontManager,'fontManager') else fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False})
bg='#f6f2e8';fg='#263b42';colors=['#d7e9ef','#c9c4b4','#80ae8b','#e8b05b','#d97767','#6e95c6']
def lon(x):return (x+.5)*360/W-180
def lat(y):return np.degrees(np.arcsin(1-2*(y+.5)/H))
old=np.where(old_a==8,2,np.where(old_a>0,1,0));new=np.where(a==8,2,np.where(a>0,1,0));delta=new.copy();delta[p['cut_mask']]=4;delta[p['newly_sea_from_inland_mask']]=5;delta[p['added_mask']]=3
def view(z,bounds):
 lo0,lo1,la0,la1=bounds;lo=np.linspace(lo0,lo1,1200);la=np.linspace(la1,la0,1000);yy=((1-np.sin(np.radians(la)))*H/2).astype(int)-y0;xx=((lo+180)*W/360).astype(int)-x0
 assert yy.min()>=0 and xx.min()>=0 and yy.max()<z.shape[0] and xx.max()<z.shape[1]
 return z[np.ix_(yy,xx)]
bounds=(lon(x0+1),lon(x1-2),lat(y1-2),lat(y0+1))
fig=plt.figure(figsize=(15,10.4),facecolor=bg)
fig.text(.045,.952,'LIVS  |  WORLD71  ミナシロの群島修正',fontsize=25,weight='bold',color=fg)
fig.text(.045,.913,'主島2 → 3、独立した小離島を3つ追加  •  他の171国域候補・地形は保持',fontsize=14,color='#586d70')
for left,z,title in [(.04,old,'R04 / 旧：大きな島2つ'),(.535,new,'局所修正候補：主島3つ＋離島')]:
 ax=fig.add_axes([left,.405,.425,.47]);ax.imshow(view(z,bounds),extent=bounds,aspect='equal',cmap=ListedColormap(colors),vmin=0,vmax=5,interpolation='nearest');ax.set_title(title,fontsize=16,weight='bold',color=fg,pad=8);ax.grid(alpha=.2);ax.tick_params(labelsize=10)
 if left>.5:
  for i,s in enumerate(rep['new_islands'][:3],1):
   x,y=s['centroid_lon'],s['centroid_lat'];ax.annotate('主島 '+str(i),(x,y),xytext=(12,8),textcoords='offset points',color='#243b42',fontsize=12,weight='bold',bbox=dict(boxstyle='round,pad=.18',fc='#fff9e9',ec='#648975',lw=.6))
  for i,s in enumerate(rep['islets'],1):
   yy,xx=s['center_pixel'];ax.scatter(lon(xx),lat(yy),s=35,facecolors='#e8b05b',edgecolors='#805837',lw=.6)
  ax.annotate('離島群',(lon(2517),lat(392)),xytext=(lon(2555),lat(396)),arrowprops=dict(arrowstyle='-',color='#8d6b3f'),fontsize=12,color='#805837')
zoom=(lon(2500),lon(2581),lat(404),lat(330));ax=fig.add_axes([.045,.09,.37,.25]);ax.imshow(view(delta,zoom),extent=zoom,aspect='equal',cmap=ListedColormap(colors),vmin=0,vmax=5,interpolation='nearest');ax.set_title('南部の差分（拡大）',fontsize=15,weight='bold',color=fg,pad=6);ax.grid(alpha=.17);ax.tick_params(labelsize=9)
fig.text(.05,.045,'赤：海峡化　青：海と接続した旧内陸水域　黄：新しい離島',fontsize=11.5,color='#586d70')
fig.text(.50,.337,'自然条件の差分確認',fontsize=17,weight='bold',color=fg)
rows=[('海峡・水域','57陸地セルを海峡化・旧内陸水域11セルが接続'),('離島','37セルを追加（3島・約161km²）'),('水系','旧流路を完全再現、新しい島の集水を再計算'),('気候・植生','東方群島の温帯条件を維持（固定気象で比較）'),('水辺農業候補','160 → 58セル。海峡化で水辺条件が減少'),('保留','局所の海流・潮汐・航行・詳細な山岳地形')]
for i,(k,v) in enumerate(rows):
 y=.298-.040*i;fig.text(.50,y,k,fontsize=12.1,weight='bold',color=fg);fig.text(.64,y,v,fontsize=11.4,color='#51686b')
fig.text(.045,.018,'現段階は世界設計用の候補地図。高解像度の島の輪郭・海底地形・実際の水供給や港湾は正式確定していない。',fontsize=11,color='#586d70')
fig.savefig(P/'LIVS-MINASHIRO-ISLANDS-01.png',dpi=140,facecolor=bg);plt.close(fig)
f=P/'LIVS-MINASHIRO-ISLANDS-01.png';Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
