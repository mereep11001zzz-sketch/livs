from pathlib import Path
import numpy as np,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
fm.fontManager.addfont(font);plt.rcParams['font.family']=fm.FontProperties(fname=font).get_name();plt.rcParams['axes.unicode_minus']=False
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);cols={'BASE':'#315e88','DRY_EVAP':'#dc9743','ICE_DEEP':'#299878'};names={'BASE':'R01 基準','DRY_EVAP':'蒸発係数0.7','ICE_DEEP':'R02 深層・氷断熱'}
labels=[x for x in cols if (P/f'{x}-audit.json').exists()]
geo=np.load(P/'BASE-monthly.npz');l=geo['land']; sea=geo['sea']; h=geo['height']; lat=np.degrees(np.arcsin(1-2*np.arange(151)/150)); lon=np.linspace(-180,180,301); geometry=(lon,lat)
def weighted(v):return np.average(v,axis=0,weights=days)
def data(x): return np.load(P/f'{x}-monthly.npz')['fields']
def render(ax,field,title,cmap,lo,hi,units):
 m=ax.pcolormesh(*geometry,np.ma.masked_invalid(field),cmap=cmap,vmin=lo,vmax=hi,shading='flat',rasterized=True)
 ax.contour(geo['lon'],geo['lat'],l,levels=[.5],colors=['#383e42'],linewidths=.22)
 ax.set_title(title,fontsize=11,loc='left',fontweight='bold');ax.set_xlim(-180,180);ax.set_ylim(-90,90)
 ax.set_xticks([-180,-90,0,90,180]);ax.set_yticks([-60,0,60]);ax.tick_params(labelsize=7)
 plt.colorbar(m,ax=ax,orientation='horizontal',pad=.09,aspect=32,fraction=.055,label=units)
fig,ax=plt.subplots(2,2,figsize=(12,8),facecolor='#f6f7f8')
a=data('BASE');aw=np.where(l>.5,weighted(a[:,0])-.006*h,weighted(a[:,2]));rain=np.divide(a[:,4].sum(0),l,out=np.full_like(l,np.nan),where=l>.05);runoff=np.divide(a[:,5].sum(0),l,out=np.full_like(l,np.nan),where=l>.05)
render(ax[0,0],aw,'01 年平均温度候補（陸：標高補正気温／海：表面）','coolwarm',-35,40,'℃')
render(ax[0,1],rain,'02 陸域 年降水量候補','YlGnBu',0,2200,'mm/年')
render(ax[1,0],runoff,'03 陸域 年流出量候補','YlGnBu',0,700,'mm/年')
render(ax[1,1],np.where(sea>.05,weighted(a[:,3]),np.nan),'04 海氷当量候補（過大な氷は不合格）','Blues',0,8,'m（8m以上同色）')
fig.suptitle('LIVS｜365日制・全球物理気候の試算 R01',x=.06,ha='left',fontsize=19,fontweight='bold')
fig.text(.06,.925,'45,000区画・元の177国地形を保持｜6年目の簡約モデル結果・気候として未採用',fontsize=10,color='#aa302b')
fig.subplots_adjust(left=.07,right=.95,top=.88,bottom=.09,hspace=.45,wspace=.18)
fig.savefig(P/'LIVS-365日気候物理試算.png',dpi=160);plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(11,8),facecolor='#f7f8fa')
metrics=[('ice_m','水面平均氷当量','m'),('net_TOA_Wm2','全球放射収支','W/m²'),('land_rain_mm','陸域降水','mm/年'),('land_runoff_mm','陸域流出','mm/年')]
for ax,(k,title,unit) in zip(axs.flat,metrics):
 for l1 in labels:
  d=json.loads((P/f'{l1}-audit.json').read_text())['annual'];ax.plot([q['year'] for q in d],[q[k] for q in d],marker='o',label=names[l1],color=cols[l1],linewidth=2)
 ax.set_title(title,loc='left',fontsize=11,fontweight='bold');ax.set_xlabel('世界年');ax.set_ylabel(unit);ax.grid(alpha=.27)
 if k=='net_TOA_Wm2':ax.axhspan(-1,1,color='#74b599',alpha=.18,label='候補基準 ±1')
axs[0,0].legend(loc='upper left',fontsize=8);axs[0,1].legend(loc='best',fontsize=8)
fig.suptitle('LIVS｜物理モデル比較・採用判定前',x=.07,ha='left',fontsize=18,fontweight='bold')
fig.text(.07,.927,'数値保存則の合格と、気候の適切さは別判定。R02は3年の対策試算。',fontsize=10,color='#a1322e')
fig.subplots_adjust(left=.09,right=.95,top=.88,bottom=.09,hspace=.38,wspace=.28)
fig.savefig(P/'LIVS-365日気候物理比較.png',dpi=155);plt.close(fig)
if 'ICE_DEEP' in labels:
 b=data('ICE_DEEP')
 fig,ax=plt.subplots(2,2,figsize=(12,8),facecolor='#f7f8fa')
 for x,arr,lab in [(0,a,'R01 6年目'),(1,b,'R02 3年目')]:
  render(ax[0,x],np.where(sea>.05,weighted(arr[:,3]),np.nan),lab+' 平均海氷当量','Blues',0,8,'m')
  render(ax[1,x],np.where(sea>.05,np.max(arr[:,3],axis=0)-np.min(arr[:,3],axis=0),np.nan),lab+' 月平均海氷当量の季節振幅','YlGnBu',0,3,'m')
 fig.suptitle('LIVS｜深層熱交換＋氷断熱の地理的比較',x=.06,ha='left',fontsize=18,fontweight='bold')
 fig.text(.06,.925,'年数が異なるため分布の参考比較。縮小・融解の実際の季節観測ではない。',fontsize=10,color='#a1322e')
 fig.subplots_adjust(left=.07,right=.95,top=.88,bottom=.09,hspace=.45,wspace=.18)
 fig.savefig(P/'LIVS-海氷候補比較.png',dpi=150);plt.close(fig)
import csv
# Use exact streamfunction face transports plotted as direction; no solved velocity.
fig,ax=plt.subplots(2,1,figsize=(11,9),facecolor='#f7f8fa')
a=data('BASE')
ocean=np.where(sea>.05,weighted(a[:,2]),np.nan)
render(ax[0],ocean,'01 水面温度と候補水平輸送（運動量未解決）','coolwarm',-10,40,'℃')
e=geo['east_ocean'];s=geo['south_ocean']
u=(e+np.roll(e,1,axis=1))*.5;v=-(s+np.vstack([np.zeros((1,300)),s[:-1]]))*.5
mag=np.hypot(u,v)
sl=(slice(2,None,5),slice(2,None,5));xx,yy=np.meshgrid(geo['lon'],geo['lat'])
ok=(sea>.7)&(mag>1e-5);u=np.where(ok,u,np.nan);v=np.where(ok,v,np.nan)
# normalized arrows show direction only; magnitude colors are water temperature.
ax[0].quiver(xx[sl],yy[sl],(u/np.maximum(mag,1e-10))[sl],(v/np.maximum(mag,1e-10))[sl],color='#173448',scale=55,width=.0016,alpha=.65)
target=list(csv.DictReader((P.parent/'livs-minashiro-south-r02/monthly-climate-design.tsv').open(encoding='utf8'),delimiter='\t'))
target=[r for r in target if r['island']=='南凪本島']
ax[1].plot(range(1,13),[float(r['air_C']) for r in target],label='南凪本島の既存設計目標',color='#334b3f',linestyle='--',marker='o')
for x in labels:
 rows=list(csv.DictReader((P/f'{x}-island-month.tsv').open(encoding='utf8'),delimiter='\t')); rows=[r for r in rows if r['island']=='南凪本島']
 ax[1].plot(range(1,13),[float(r['air_C']) for r in rows],label=names[x],color=cols[x],marker='o')
ax[1].set_title('02 ミナシロ南凪本島｜月平均気温候補と設計目標',loc='left',fontweight='bold');ax[1].set_ylabel('℃');ax[1].set_xticks(range(1,13));ax[1].set_xlabel('世界月');ax[1].grid(alpha=.24);ax[1].legend(ncol=2,fontsize=8)
fig.suptitle('LIVS｜海洋輸送と地域気候の検証境界',x=.07,ha='left',fontsize=18,fontweight='bold')
fig.text(.07,.93,'海流矢印は流線関数候補の方向。南凪は既存地形を保持して照合し、数値を強制しない。',fontsize=10,color='#aa302b')
fig.subplots_adjust(left=.09,right=.94,top=.87,bottom=.07,hspace=.49)
fig.savefig(P/'LIVS-海洋輸送と南凪気候.png',dpi=150);plt.close(fig)
