#!/usr/bin/env python3
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.patheffects import withStroke
from PIL import Image
P=Path(__file__).resolve().parent;r=json.load(open(P/'ice-review.json'));cr=json.load(open(P/'conditioned-review.json'))
a=np.load(P/'c7-ice-candidate.npz');b=np.load(P/'conditioned-surface.npz');z=np.load(P.parent/'world-water-terrain-r01/elevation-candidate.npz')
C=a['c7_mask'];t=a['grounded_thickness_m']+b['surface_raise_m'];s=a['shelf_thickness_m'];bed=z['height_m'];surface=bed+t;H,W=C.shape;R=1250
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
# South polar equal-area map: use exact original raster masks and invert projection.
lim=720.;k=850;v=np.linspace(-lim,lim,k);X,Y=np.meshgrid(v,v);rad=np.hypot(X,Y);la=-90+np.degrees(2*np.arcsin(np.minimum(rad/(2*R),1)));lo=np.degrees(np.arctan2(X,Y));iy=np.clip(((1-np.sin(np.radians(la)))*H/2).astype(int),0,H-1);ix=((lo+180)*W/360).astype(int)%W
sel=(iy,ix);cm=colors.LinearSegmentedColormap.from_list('ice',['#ebf5f5','#b3d7e3','#7fb4cb','#397ca5','#2d5179'])
rgba=np.full((k,k,3),[220,235,240],np.uint8);rgba[z['landmask'][sel]]=[184,177,156];rgba[C[sel]& (t[sel]==0)]=[180,126,76];rgba[t[sel]>0]=(cm(np.clip(t[sel][t[sel]>0]/2400,0,1))[:,:3]*255).astype(np.uint8);rgba[s[sel]>0]=[92,206,209]
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(13,9),facecolor='#f6f3ec')
fig.text(.045,.96,'LIVS  |  C7 極地大陸・氷床候補 01',fontsize=25,weight='bold',color='#183f4a')
fig.text(.045,.916,'岩盤を保持し、氷厚・表面高度・流出方向・海上に浮く棚氷を分離',fontsize=13,color='#526d73')
ax=fig.add_axes([.045,.20,.53,.65]);ax.imshow(rgba,extent=[-lim,lim,-lim,lim],origin='lower',aspect='equal',interpolation='nearest')
def project(lo,la):
    rad=2*R*np.sin(np.radians(90+np.asarray(la))/2);return rad*np.sin(np.radians(lo)),rad*np.cos(np.radians(lo))
for p in cr['paths']:
    ids=np.array(p['path_cells']);px,py=project(lon[ids%W],lat[ids//W]);ax.plot(px,py,color='#183a55',lw=1.6);ax.scatter(px[-1],py[-1],s=24,c='#ffffff',edgecolor='#183a55',linewidth=.8)
    ax.text(px[-1],py[-1],p['id'][-3:],fontsize=10,color='#183a55',weight='bold',path_effects=[withStroke(linewidth=3,foreground='white')])
for lo0,la0,label in [(-6,-85.815,'内陸比較'),(60,-63,'沿岸比較')]:
    x,y=project(lo0,la0);ax.scatter(x,y,marker='o',s=48,color='white',edgecolor='#322b25');ax.text(x+11,y+8,label,fontsize=10,path_effects=[withStroke(linewidth=3,foreground='white')])
ax.set_xlim(-lim,lim);ax.set_ylim(-lim,lim);ax.set_xticks([]);ax.set_yticks([]);ax.set_title('南極点を中心とした等面積投影',loc='left',fontsize=13,weight='bold',color='#183f4a')
cb=fig.colorbar(plt.cm.ScalarMappable(norm=colors.Normalize(0,2400),cmap=cm),ax=ax,orientation='horizontal',fraction=.035,pad=.055);cb.set_label('接地氷の厚さ m')
fig.legend(handles=[Patch(fc='#b47e4c',label='露岩・氷のない地面'),Patch(fc='#5cced1',label='浮いている棚氷候補'),Line2D([0],[0],color='#183a55',label='氷表面の流出方向候補')],loc='lower center',bbox_to_anchor=(.31,.111),ncol=3,frameon=False,fontsize=9)
# Sample one meridional bed / surface section through the polar interior.
ax2=fig.add_axes([.625,.51,.33,.31]);co=int(((-6+180)%360)*W/360);op=(co+W//2)%W
y=np.arange(H);D0=R*np.radians(lat+90);xx=np.r_[-D0[::-1],D0];bb=np.r_[bed[::-1,co],bed[:,op]].astype(float);ss=np.r_[surface[::-1,co],surface[:,op]].astype(float);m=np.r_[C[::-1,co],C[:,op]]
# Sort along distance; mask non-C7 land/ocean, and use actual axis values only.
idx=np.argsort(xx);xx=xx[idx];bb=bb[idx];ss=ss[idx];m=m[idx];bb[~m]=np.nan;ss[~m]=np.nan
ax2.fill_between(xx,bb,ss,color='#9ac9db',alpha=.85,label='氷床');ax2.plot(xx,bb,color='#8b724c',lw=1.5,label='岩盤');ax2.plot(xx,ss,color='#2f789c',lw=1.5,label='氷床表面');ax2.set_xlim(-600,600);ax2.set_ylim(0,3700);ax2.set_xlabel('極点からの距離 km');ax2.set_ylabel('標高 m');ax2.set_title('内陸の断面（6°W–174°E）',loc='left',fontsize=13,weight='bold',color='#183f4a');ax2.legend(fontsize=9,frameon=False);ax2.grid(alpha=.2)
fig.text(.625,.415,'C7本土の95.38%を接地氷候補に',fontsize=15,weight='bold',color='#35616b')
fig.text(.625,.37,'最大厚さ 約2,399m / 最高表面 約3,410m',fontsize=11,color='#526d73')
fig.text(.625,.327,'沿岸比較域：406セル中168セルを露岩に保持',fontsize=11,color='#526d73')
fig.text(.625,.284,'海のまま浮く棚氷候補：5箇所',fontsize=11,color='#526d73')
fig.text(.625,.241,'氷表面の局所低所147→0（方向の試算）',fontsize=11,color='#526d73')
fig.text(.625,.198,'既存の外縁に到達する経路は流出先を維持',fontsize=11,color='#526d73')
fig.text(.045,.08,'接地氷を表面状態として追加し、元の海陸マスク・岩盤・C7以外の生態候補を維持。',fontsize=12,weight='bold',color='#35616b')
fig.text(.045,.039,'氷床の形状候補であり、氷の流速・長期の質量平衡・海底との接続・棚氷の維持・実際の生育は未確定。',fontsize=11,color='#526d73')
p=P/'LIVS-WORLD-C7-ICE-01.png';fig.savefig(p,dpi=135,facecolor=fig.get_facecolor());plt.close(fig);Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
