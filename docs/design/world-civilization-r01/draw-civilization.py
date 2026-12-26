from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False})
r=np.load(D/'world-resources-r01/resources-candidate.npz');L=r['landmask'];farm=r['agricultural_settlement_context'];ir=r['irrigation_context'];H,W=L.shape
review=json.load(open(P/'civilization-review.json'));nodes=review['nodes'];routes=review['routes']
lat=np.linspace(89.95,-89.95,1000);lon=np.linspace(-179.95,179.95,2000)
iy=((1-np.sin(np.radians(lat)))*H/2).astype(int).clip(0,H-1);ix=((lon+180)*W/360).astype(int).clip(0,W-1)
z=np.where(L,1,0);z=np.where(ir,2,z);z=np.where(farm,3,z)
fig=plt.figure(figsize=(16,10.2),facecolor='#f6f2e8')
ax=fig.add_axes([.035,.325,.93,.575]); ax.imshow(z[np.ix_(iy,ix)],extent=[-180,180,-90,90],aspect='equal',cmap=ListedColormap(['#d8eaf1','#e2d7ba','#c8b378','#88aa87']),vmin=0,vmax=3,interpolation='nearest')
ax.set_xlim(-180,180);ax.set_ylim(-90,90); ax.set_xticks(np.arange(-150,180,30));ax.set_yticks(np.arange(-60,90,30));ax.grid(alpha=.22,color='#52727e',linewidth=.5);ax.tick_params(labelsize=10,color='#8998a0')
for s in ax.spines.values():s.set_color('#8da4ad')
for q in routes:
 if q['status']!='geometric candidate':continue
 p=np.asarray(q['points']); jumps=np.where(abs(np.diff(p[:,0]))>180)[0]+1
 for part in np.split(p,jumps):
  ax.plot(part[:,0],part[:,1],color='#2f6e8c' if q['sea_cells'] else '#995c36',lw=1.5,alpha=.88,linestyle='--' if q['sea_cells'] else '-')
offsets={'CV01':(-20,9),'CV02':(-19,-17),'CV03':(0,-16),'CV04':(11,9),'CV05':(-4,10),'CV06':(-26,11),'CV07':(12,12),'CV08':(9,10),'CV09':(15,-9),'CV10':(-20,6),'CV11':(-10,12),'CV12':(10,12),'CV13':(11,10),'CV14':(11,-10),'CV15':(12,-12),'CV16':(13,9),'CV17':(9,10)}
for n in nodes:
 x,y=n['lon_lat'];ax.scatter(x,y,s=48,c='#843d2d',edgecolors='white',linewidths=.7,zorder=5)
 dx,dy=offsets[n['id']];ax.annotate(n['id'],(x,y),xytext=(dx,dy),textcoords='offset points',ha='center',va='center',fontsize=10,color='#29241f',bbox=dict(boxstyle='round,pad=.16',facecolor='#fff9e9',edgecolor='#b18a73',linewidth=.6),arrowprops=dict(arrowstyle='-',color='#7c5948',lw=.65),zorder=6)
fig.text(.04,.95,'LIVS  |  WORLD66  文明の発祥・初期交流の候補',fontsize=23,weight='bold',color='#233c46')
fig.text(.04,.914,'R04地理＋WORLD65自然適性を維持  •  17流域例・14格子経路  •  歴史・国境・都市の確定ではない',fontsize=13,color='#506873')
fig.text(.055,.282,'緑：天水農業＋水辺　　黄：水不足・水辺近傍（調査）　　茶線：陸上候補　　青破線：沿岸海域を含む候補',fontsize=12,color='#31444b')
# Four columns, readable short caption labels.
groups=[nodes[:5],nodes[5:10],nodes[10:14],nodes[14:]]
for x,g in zip([.055,.30,.55,.76],groups):
 for i,n in enumerate(g):
  label=n['label'].replace('C1','').replace('C2','').replace('C3','').replace('C4','').replace('C5','').replace('C6','')
  fig.text(x,.247-.035*i,n['id']+'  '+label,fontsize=12,color='#332e29')
fig.text(.055,.045,'地図上の点は流域内の立地例。線は粗い地形・海陸上の接続試算であり、古代の道・港・航路・交易史ではない。',fontsize=12,color='#5e665e')
fig.savefig(P/'LIVS-WORLD-CIVILIZATION-01.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
f=P/'LIVS-WORLD-CIVILIZATION-01.png';im=Image.open(f).convert('RGB');im.quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
