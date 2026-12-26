from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
r=json.loads((P/'atlas-review.json').read_text());z=np.load(P/'atlas-candidate.npz')['territorial_index'];ref=np.load(P/'reference-raster.npz')['source_filled_same_land'];ids=r['id_grid_index'];idx={k:i for i,k in enumerate(ids)}
n=json.loads((D/'world-nations-r01/nations-review.json').read_text())['countries'];H,W=z.shape
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.unicode_minus':False})
bg='#f6f2e8';fg='#263b42'
# Assign contrastful colors to adjacent territories; colors deliberately do not denote language family or nation power.
pal=['#c6dbb2','#efcfac','#c0c9e6','#e8b8bc','#a8d7d0','#eadb9b','#b9d5e8','#d8c1e1','#d7c5a7','#afc9a1','#f1bda5','#a6bac7']
from matplotlib.colors import to_rgb
nb={x['id']:set() for x in r['territories']}
for a,b in r['land_adjacencies']:nb[a].add(b);nb[b].add(a)
color={}
for k in sorted(nb,key=lambda x:(-len(nb[x]),x)):
 used={color[v] for v in nb[k] if v in color};color[k]=next(i for i in range(len(pal)) if i not in used)
rgb=np.empty((len(ids),3),np.uint8);rgb[:]=[218,232,237]
for q,i in color.items():rgb[idx[q]]=np.round(np.array(to_rgb(pal[i]))*255).astype(np.uint8)
rgb[idx['C7-RESERVED']]=[208,214,210];rgb[idx['ISLE-UNRESOLVED']]=[130,132,132]
def outline(a):
 b=np.zeros_like(a,dtype=bool)
 b[:,1:]|=(a[:,1:]!=a[:,:-1])&(a[:,1:]>0)&(a[:,:-1]>0)
 b[1:,:]|=(a[1:,:]!=a[:-1,:])&(a[1:,:]>0)&(a[:-1,:]>0)
 return b
def view(a,bounds=(-180,180,-90,90),nx=2400,ny=1200,lookup=None):
 x0,x1,y0,y1=bounds;la=np.linspace(y1,y0,ny);lo=np.linspace(x0,x1,nx)
 iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int)%W
 vv=a[np.ix_(iy,ix)]
 mm=(lookup[vv] if lookup is not None else rgb[vv]).copy()
 mm[outline(vv)]=[85,99,98]
 return mm
fig=plt.figure(figsize=(16,12),facecolor=bg)
ax=fig.add_axes([.045,.375,.91,.52]);ax.imshow(view(z),extent=[-180,180,-90,90],aspect='equal',interpolation='nearest');ax.set_xlim(-180,180);ax.set_ylim(-90,90)
ax.set_xticks(np.arange(-150,180,30));ax.set_yticks(np.arange(-60,90,30));ax.tick_params(labelsize=9,length=0,color='#7c959d');ax.grid(alpha=.15,lw=.5,color='#5b727c')
for sp in ax.spines.values():sp.set_color('#99aeb7')
offset={'N01':(0,11),'N02':(-11,8),'N03':(-10,10),'N04':(0,10),'N05':(11,-11),'N06':(-15,10),'N07':(0,17),'N08':(19,-2),'N09':(12,-9),'N10':(-7,-12),'N11':(-13,11),'N12':(0,12),'N13':(5,-13),'N14':(12,8),'N15':(1,-12),'N16':(-10,8),'N17':(12,5),'N18':(-9,8),'N19':(7,-10),'N20':(-9,12),'N21':(13,8),'N22':(-9,-13),'N23':(14,9),'N24':(12,10),'N25':(-14,7),'N26':(10,4),'N27':(10,-7),'N28':(10,-9),'N29':(-12,7),'N30':(12,-4)}
for p in n:
 x,y=p['anchor_lon_lat'];ax.scatter(x,y,c='#253c46',s=19,edgecolors='white',linewidths=.35,zorder=5)
 ax.annotate(p['id'][1:],(x,y),xytext=offset[p['id']],textcoords='offset points',ha='center',va='center',fontsize=9,color='#253c46',bbox=dict(boxstyle='round,pad=.13',facecolor='#fff9e9',edgecolor='#839196',linewidth=.55),arrowprops=dict(arrowstyle='-',color='#71838a',lw=.55),zorder=6)
fig.text(.045,.952,f'LIVS  |  WORLD70  世界の領域案・{r["country_count"]}区画',fontsize=25,weight='bold',color=fg)
fig.text(.045,.918,f'30の主要国原型＋{r["anonymous_regions"]}の未命名候補  •  R04陸地を維持  •  色は領域を区別、国力や言語を表さない',fontsize=12.5,color='#586d70')
fig.text(.045,.332,'現実の領域輪郭を参考に、LIVSで統合・分割した比較例',fontsize=15,weight='bold',color=fg)
# comparison of three actual local cases, left reference & right candidate side by side
cases=[('北部大陸｜N20 / N23',(-145,-49,42,75)),('独立大陸｜N28 / N29',(56,111,-44,-11)),('東方半島｜N07',(110,142,24,49))]
ref_rgb=np.zeros((len(r['reference_coverage']['codes']),3),np.uint8);ref_rgb[:]=[218,232,237]
rng=np.random.default_rng(70)
for i in range(1,len(ref_rgb)):ref_rgb[i]=np.array([185,181,168])+rng.integers(-32,43,3)
for j,(title,bounds) in enumerate(cases):
 xx=.045+j*.316;fig.text(xx,.302,title,fontsize=12.3,weight='bold',color=fg)
 for k,arr,lookup in [(0,ref,ref_rgb),(1,z,None)]:
  aa=fig.add_axes([xx+k*.15,.125,.142,.14]);aa.imshow(view(arr,bounds,500,400,lookup),extent=bounds,aspect='auto',interpolation='nearest');aa.set_xticks([]);aa.set_yticks([]);aa.set_title('変形した参照' if k==0 else 'LIVS候補',fontsize=10,color='#586d70',pad=5)
  for s in aa.spines.values():s.set_color('#a3b1b4')
fig.text(.045,.093,'北部・独立大陸で地域を分割、東方半島などで統合。別大陸の飛地や新しい島も、独自の領域史として扱う。',fontsize=12,color=fg)
fig.text(.045,.055,'C7極地は管轄未決。ミナシロの3〜4主島条件は現R04では未達（大きな陸地が2つ）。地形の再編集は行っていない。',fontsize=11.7,color='#586d70')
fig.text(.045,.025,'参照：Natural Earth 1:110m Admin 0（public domain）をR03変形＋R04移動に適用。現実の主権・国名・国境の採用ではない。',fontsize=10,color='#586d70')
fig.savefig(P/'LIVS-WORLD-ATLAS-01.png',dpi=140,facecolor=bg);plt.close(fig)
f=P/'LIVS-WORLD-ATLAS-01.png';Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
