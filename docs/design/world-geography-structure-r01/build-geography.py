from pathlib import Path
import json,numpy as np,matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap
import matplotlib.patheffects as pe
HERE=Path(__file__).resolve().parent
maskp=HERE/'landmask-r04-rle.json'
if not maskp.exists():maskp=HERE.parent/'world-map-draft-r04'/'landmask-r04-rle.json'
o=json.load(open(maskp));w,h=o['width'],o['height'];m=np.zeros((h,w),bool)
for y,rs in enumerate(o['rows']):
 for a,b in rs:m[y,a:b]=1
z=json.load(open(HERE/'zones.json'))
fp=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fb=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
plt.rcParams['svg.fonttype']='none'
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(13.7,8.5),facecolor='#f7f5ef')
fig.text(.055,.95,'LIVS  |  地形・地質の骨格案 01',fontproperties=fb,fontsize=25,color='#21362f')
fig.text(.055,.913,'R04の海岸線を維持  /  高地・断裂・海溝の配置候補  /  標高・地質年代・プレート境界は未確定',fontproperties=fp,fontsize=11,color='#52675d')
ax=fig.add_axes([.055,.32,.89,.545])
ax.imshow(m,extent=(-180,180,-1,1),interpolation='nearest',aspect='auto',cmap=ListedColormap(['#bad4dc','#dedec7']))
ax.set_xlim(-180,180);ax.set_ylim(-1,1)
for lon in range(-180,181,30): ax.axvline(lon,color='#617f82',lw=.4,alpha=.26,zorder=1)
for lat in [-66.6,-23.4,0,23.4,66.6]:
 yy=np.sin(np.deg2rad(lat));ax.axhline(yy,color='#507b80',lw=.9,ls=':' if lat else '--',alpha=.65,zorder=2)
ax.set_xticks(np.arange(-180,181,60));ax.set_xticklabels([f'{abs(x)}°'+('E' if x>0 else 'W' if x<0 else '') for x in np.arange(-180,181,60)],fontsize=9,color='#52675d')
ticks=[-66.6,-23.4,0,23.4,66.6];ax.set_yticks(np.sin(np.radians(ticks)));ax.set_yticklabels([f'{abs(x):g}°'+('N' if x>0 else 'S' if x<0 else '') for x in ticks],fontsize=9,color='#52675d')
ax.tick_params(length=0,pad=5);[s.set_color('#9db0ae') for s in ax.spines.values()]
fig.text(.055,.878,'等積図 / 緯度線は日照の基準で、気候の境界ではない',fontproperties=fp,fontsize=9.5,color='#52675d')
colors={'young':'#a94c35','old':'#89652c','rift':'#795b8e','ocean':'#205978'}
# locations of small identifier labels in longitude/latitude
labels={'G01':(84,38),'G02':(152,34),'G03':(21,57),'G04':(9,4),'G05':(-137,48),'G06':(-67,40),'G07':(-86,-30),'G08':(-45,-5),'G09':(78,-27),'G10':(-99,-15)}
checks={}
for f in z['features']:
 p=np.array(f['points'],float);samples=np.concatenate([np.linspace(a,b,101) for a,b in zip(p[:-1],p[1:])]);x=((samples[:,0]+180)/360*w).astype(int);y=((1-np.sin(np.radians(samples[:,1])))*h/2).astype(int)
 wet=m[y,x];land=f['type']!='ocean';checks[f['id']]={'sample_count':len(samples),'land_count':int(wet.sum()),'matches_medium':bool(wet.all() if land else not wet.any())}
 assert checks[f['id']]['matches_medium']
 xx=p[:,0];yy=np.sin(np.radians(p[:,1]));c=colors[f['type']]
 if land: ax.plot(xx,yy,color=c,alpha=.16,lw=12,solid_capstyle='round',zorder=3)
 ax.plot(xx,yy,color=c,lw=2.7,ls=(0,(4,2)) if not land else (0,(2,1)) if f['type']=='rift' else '-',solid_capstyle='round',zorder=4)
 lx,la=labels[f['id']];ax.text(lx,np.sin(np.radians(la)),f['id'],ha='center',va='center',fontproperties=fb,fontsize=9,color=c,zorder=6,bbox=dict(boxstyle='round,pad=.21',facecolor='#f7f5ef',edgecolor=c,lw=.6))
for lid,lon,lat in [('C1',102,55),('C2',16,64),('C3',5,22),('C4',-108,61),('C5',-60,-14),('C6',87,-24),('C7',30,-75)]:
 if lid=='C6':lon,lat=86,-34
 if lid=='C5':lon,lat=-56,-32
 ax.text(lon,np.sin(np.radians(lat)),lid,color='#2e554a',fontproperties=fb,fontsize=11,ha='center',va='center',zorder=5,path_effects=[pe.withStroke(linewidth=2,foreground='#f7f5ef')])
ax.scatter([131.4],[np.sin(np.radians(34.5181))],s=52,marker='*',color='#dfb442',edgecolor='#593f16',linewidth=.6,zorder=6)
ax.text(139,np.sin(np.radians(27)), '東方群島候補',fontproperties=fp,fontsize=8.5,color='#493d26',ha='left',path_effects=[pe.withStroke(linewidth=2,foreground='#e7edeb')],zorder=7)
# legend as concise four labels
legend=[('young','新しい山地候補'),('old','古い高地候補'),('rift','隆起・断裂帯候補'),('ocean','海溝・島弧候補')]
for i,(t,label) in enumerate(legend):
 x=.057+i*.233
 fig.add_artist(Line2D([x,x+.026],[.264,.264],transform=fig.transFigure,color=colors[t],lw=3,ls='--' if t=='ocean' else ':' if t=='rift' else '-'))
 fig.text(x+.036,.264,label,va='center',fontsize=11,fontproperties=fb,color='#34463c')
# List with 2 columns 5 rows
for i,f in enumerate(z['features']):
 j=i%5;col=i//5;xx=.056+col*.47;yy=.215-j*.032
 fig.text(xx,yy,f['id'],fontsize=10.3,fontproperties=fb,color=colors[f['type']])
 fig.text(xx+.044,yy,f['name'],fontsize=10.3,fontproperties=fp,color='#34463c')
fig.text(.055,.031,'次工程：プレート領域の閉合・相対運動 → 海底/標高の断面 → 流域・河川 → 気候と生態。極地・群島の詳細は後続。',fontsize=9.5,fontproperties=fp,color='#52675d')
fig.savefig(HERE/'LIVS-GEOGRAPHY-STRUCTURE-01.png',dpi=160,facecolor=fig.get_facecolor())
fig.savefig(HERE/'LIVS-GEOGRAPHY-STRUCTURE-01.svg',facecolor=fig.get_facecolor())
json.dump({'status':'候補の線が基準マスクの陸/海に一致するかのみ。地質・プレート運動・標高は未検証。','land_fraction_pct':float(m.mean()*100),'checks':checks},open(HERE/'checks.json','w'),ensure_ascii=False,indent=2)
