from pathlib import Path
import numpy as np, json, csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;B=P.parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fm.fontManager.addfont(font);plt.rcParams['font.family']=fm.FontProperties(fname=font).get_name();plt.rcParams['axes.unicode_minus']=False
def logrows(f):
 r=[]
 for l in f.read_text().splitlines():
  try:
   a=l.index('{');o,_=json.JSONDecoder().raw_decode(l[a:]);r.append(o)
  except:pass
 return r
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31])
base=json.loads((B/'livs-physical-climate-r01/BASE-audit.json').read_text())['annual'];deep=json.loads((B/'livs-physical-climate-r01/ICE_DEEP-audit.json').read_text())['annual']
for a in (base,deep):
 for r in a:r['sea_ice_m']=r['ice_m']
series=[('R01旧基準','#999999',base),('R02深層・断熱','#7995a7',deep),('R03有限塩水・2層','#b13a37',logrows(P/'warm75.log')),('R04バルク交換','#f5a54b',logrows(P/'bulk75.log')),('R05放射改良・暖開始','#168075',logrows(P/'radiative75.log')),('R05放射改良・冷開始','#603fa0',logrows(P/'radiativecold75.log'))]
fig,ax=plt.subplots(2,2,figsize=(12,8),facecolor='#f5f7f7')
for aa,(k,title,unit) in zip(ax.flat,[('air_C','01 全球平均大気温度','℃'),('sea_ice_m','02 水面平均氷厚／旧当量','m'),('net_TOA_Wm2','03 全球年放射収支','W/m²'),('land_rain_mm','04 陸域年降水','mm/年')]):
 for name,c,rr in series:
  if rr:aa.plot([x['year'] for x in rr],[x[k] for x in rr],marker='o',linewidth=2,color=c,label=name)
 if k=='net_TOA_Wm2':aa.axhspan(-1,1,alpha=.15,color='green')
 aa.set_title(title,loc='left',fontweight='bold');aa.set_ylabel(unit);aa.set_xlabel('世界年');aa.grid(alpha=.25)
ax[0,0].legend(fontsize=8,loc='best');fig.suptitle('LIVS｜物理気候改良候補の実行比較',x=.07,ha='left',fontsize=18,fontweight='bold');fig.text(.07,.925,'旧R01/R02の格子と新候補75×150は異なる。R03/R04は過冷却のため途中停止。',fontsize=10,color='#a32d2d')
fig.subplots_adjust(left=.08,right=.95,top=.86,bottom=.08,hspace=.45,wspace=.23);fig.savefig(P/'LIVS-気候物理R02比較.png',dpi=150);plt.close(fig)
def draw_map(ax,lon,lat,a,title,cm,v0,v1,unit,coast=None):
 m=ax.pcolormesh(lon,lat,np.ma.masked_invalid(a),shading='auto',cmap=cm,vmin=v0,vmax=v1)
 if coast is not None:ax.contour(lon,lat,coast,levels=[.5],colors=['#29333a'],linewidths=.3)
 ax.set_title(title,loc='left',fontweight='bold',fontsize=10);ax.tick_params(labelsize=7);plt.colorbar(m,ax=ax,orientation='horizontal',pad=.1,aspect=35,fraction=.06,label=unit)
if (P/'RADIATIVE75-monthly.npz').exists():
 f=np.load(P/'RADIATIVE75-monthly.npz');a=f['fields'];l=f['land'];s=f['sea'];lon=f['lon'];lat=f['lat']
 mean=lambda j:np.average(a[:,j],axis=0,weights=days)
 rain=np.divide(a[:,7].sum(0),l,out=np.full_like(l,np.nan),where=l>.03)
 fig,axs=plt.subplots(2,2,figsize=(12,8),facecolor='#f5f7f7')
 draw_map(axs[0,0],lon,lat,mean(0),'01 年平均下層大気温度','coolwarm',-15,30,'℃',l)
 draw_map(axs[0,1],lon,lat,np.where(s>.03,mean(3),np.nan),'02 年平均海水温','coolwarm',-2,35,'℃',l)
 draw_map(axs[1,0],lon,lat,rain,'03 陸域年降水','YlGnBu',0,1500,'mm/年',l)
 draw_map(axs[1,1],lon,lat,np.where(s>.03,np.max(a[:,5],axis=0),np.nan),'04 月平均海氷物理厚の最大値','Blues',0,1,'m',l)
 fig.suptitle('LIVS｜R05 改良後の全球月次気候候補',x=.07,ha='left',fontsize=18,fontweight='bold');fig.text(.07,.925,'地形は固定。色は実行値、正式採用ではない。海氷は有限の氷質量から計算。',fontsize=10,color='#a32d2d')
 fig.subplots_adjust(left=.07,right=.95,top=.86,bottom=.07,hspace=.45,wspace=.23);fig.savefig(P/'LIVS-気候物理R02全球.png',dpi=150);plt.close(fig)
 # Southern island verification; previous target no forced correction.
 fig,ax=plt.subplots(figsize=(11,5.5),facecolor='#f5f7f7')
 t=list(csv.DictReader((B/'livs-minashiro-south-r02/monthly-climate-design.tsv').open(encoding='utf8'),delimiter='\t'));t=[r for r in t if r['island']=='南凪本島']
 ax.plot(range(1,13),[float(r['air_C']) for r in t],'--o',color='#334b3f',label='南凪の既存設計目標')
 for case,name,c in [('RADIATIVE75','R05 暖開始','#168075'),('RADIATIVE_COLD75','R05 冷開始','#603fa0'),('RADIATIVE_FINE150','R05 細格子（2年目）','#2584c7')]:
  p=P/f'{case}-island-month.tsv'
  if p.exists():
   rr=[r for r in csv.DictReader(p.open(),delimiter='\t') if r['island']=='南凪本島'];ax.plot(range(1,13),[float(r['air_C']) for r in rr],'-o',color=c,label=name)
 p=B/'livs-physical-climate-r01/BASE-island-month.tsv'
 if p.exists():
  rr=[r for r in csv.DictReader(p.open(),delimiter='\t') if r['island']=='南凪本島'];ax.plot(range(1,13),[float(r['air_C']) for r in rr],'-o',color='#999999',label='旧R01')
 ax.set_xticks(range(1,13));ax.set_xlabel('世界月');ax.set_ylabel('℃');ax.legend(fontsize=9,ncol=2);ax.grid(alpha=.3);ax.set_title('ミナシロ・南凪本島の月平均気温｜設計目標は維持',loc='left',fontweight='bold',fontsize=14);fig.tight_layout();fig.savefig(P/'LIVS-南凪気候再比較.png',dpi=160);plt.close(fig)
# real regional fixture bathymetry and wind-driven output (not climate current)
f=np.load(P/'current-wind20.npz');x=f['lon'];y=f['lat'];wet=f['wet'];d=f['depth'];eta=f['eta'];u=f['u'];v=f['v']
fig,axs=plt.subplots(1,2,figsize=(12,5),facecolor='#f5f7f7')
draw_map(axs[0],x,y,np.where(wet,d,np.nan),'01 ミナシロ近傍の既存海深','Blues',0,9000,'m')
draw_map(axs[1],x,y,np.where(wet,eta*1000,np.nan),'02 風応力を与えた2日後の海面変位','coolwarm',-3,3,'mm')
xx,yy=np.meshgrid(x,y);sl=(slice(None,None,2),slice(None,None,2));U=np.where(wet,(u+np.concatenate([np.zeros((u.shape[0],1)),u[:,:-1]],axis=1))/2,np.nan);V=np.where(wet,-(v+np.vstack([np.zeros((1,v.shape[1])),v[:-1]]))/2,np.nan)
qv=axs[1].quiver(xx[sl],yy[sl],U[sl],V[sl],color='#24313d',scale=.22,width=.003);axs[1].quiverkey(qv,.82,.92,.01,'0.01 m/s',labelpos='W',coordinates='axes')
fig.suptitle('LIVS｜海流：回転浅水方程式の地域実証',x=.06,ha='left',fontsize=18,fontweight='bold');fig.text(.06,.90,'固定地形449海区画・深さ積分流速／閉じた試験領域。全球海流への接続はまだ。',fontsize=10,color='#a32d2d')
fig.subplots_adjust(left=.07,right=.95,bottom=.19,top=.80,wspace=.25);fig.savefig(P/'LIVS-海流物理局所検証.png',dpi=160);plt.close(fig)
# atmosphere pressure-wave actual state
f=np.load(P/'air-wave6.npz');fig,axs=plt.subplots(1,2,figsize=(12,5),facecolor='#f5f7f7')
draw_map(axs[0],f['lon'],f['lat'],f['initial_eta'],'01 初期の大気等価水柱摂動','coolwarm',-3,20,'m')
draw_map(axs[1],f['lon'],f['lat'],f['eta'],'02 6世界時間後の摂動','coolwarm',-3,3,'m')
fig.suptitle('LIVS｜乾燥大気：球面圧力波・回転の実証',x=.06,ha='left',fontsize=18,fontweight='bold');fig.text(.06,.90,'気圧の代用の浅水等価水柱モデル。実際の全球湿潤大気には未接続。',fontsize=10,color='#a32d2d')
fig.subplots_adjust(left=.07,right=.95,bottom=.19,top=.80,wspace=.25);fig.savefig(P/'LIVS-大気圧力波物理検証.png',dpi=155);plt.close(fig)
