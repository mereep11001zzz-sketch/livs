"""W106 fixed inputs: stable-id-mapping.json and territorial-allocation-candidate.npz.
Usage: python compare-regions.py SOURCE_DIR OUTPUT_DIR
No political assignment: edge contact is grid-only. No terrain or road validation."""
import sys,json,collections, pathlib,numpy as np
from scipy.ndimage import label,binary_dilation,distance_transform_edt
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
s,o=map(pathlib.Path,sys.argv[1:]);o.mkdir(exist_ok=True,parents=True)
d=json.loads((s/'stable-id-mapping.json').read_text());n=np.load(s/'territorial-allocation-candidate.npz');a=n['territorial_index_candidate'];land=n['physical_land_candidate'];status=n['allocation_status']; names={r['stable_grid_index']:r['country_id'] for r in d['existing_candidate_ids']}; pending={r['reference_code']:r['temporary_numeric_code'] for r in d['reference_mappings']}
refs=['OMN','ARE','KWT','QAT','PSX']; jp=['オマーン','UAE','クウェート','カタール','パレスチナ地域']; colors=['#de9c43','#d36a83','#5bc7b6','#96a4e9','#cfbde5'];cross=np.array([[0,1,0],[1,1,1],[0,1,0]])
area=4*np.pi*1250**2/a.size
results={}
for ref,jpname in zip(refs,jp):
 m=a==pending[ref];r,c=np.nonzero(m);l,k=label(m,structure=cross);size=np.bincount(l.ravel())[1:];near=binary_dilation(m,structure=cross)&~m
 v,count=np.unique(a[near],return_counts=True);neighbors={names.get(int(x),f'pending_or_special_{x}'):int(y) for x,y in zip(v,count) if x!=0}
 results[ref]={'reference_ja':jpname,'temporary_grid_code':pending[ref],'cells':int(m.sum()),'area_km2':round(float(m.sum()*area),3),'component_sizes':sorted(size.tolist(),reverse=True),'boundary_adjacent_cells':neighbors,'water_neighbor_cells':int((near&~land).sum()),'bbox_grid':[int(r.min()),int(r.max()),int(c.min()),int(c.max())]}
assert sum(x['cells'] for x in results.values())==4043
assert all(np.all(land[a==pending[x]]) for x in refs)
(o/'region-geometry.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
fig,axes=plt.subplots(1,2,figsize=(14,7.5),gridspec_kw={'width_ratios':[1.6,1]})
base=np.zeros(a.shape,dtype='uint8');base[land]=1;base[(a>=175)&land]=2
for i,ref in enumerate(refs):base[a==pending[ref]]=i+3
cmap=ListedColormap(['#203d51','#dedbd1','#a5adaf']+colors)
for ax,rr,title in zip(axes,[refs[:4],refs[4:]],['湾岸4地域','東地中海の1地域']):
 points=np.isin(a,[pending[x] for x in rr]);r,c=np.nonzero(points);pad=50 if len(rr)>1 else 30;y0=max(0,r.min()-pad);y1=min(1500,r.max()+pad+1);x0=max(0,c.min()-pad);x1=min(3000,c.max()+pad+1)
 ax.imshow(base[y0:y1,x0:x1],cmap=cmap,vmin=0,vmax=7,extent=[x0,x1,y1,y0],interpolation='nearest')
 for x in rr:
  m=a==pending[x];r2,c2=np.nonzero(m);i=refs.index(x);labeltext=f'{jp[i]}\n{results[x]["area_km2"]:,.0f} km²'
  p=(float(c2.mean()),float(r2.mean()));off={'KWT':(-85,10),'QAT':(-90,12),'ARE':(22,-5),'OMN':(14,-8),'PSX':(12,10)}[x]
  ax.annotate(labeltext,p,xytext=off,textcoords='offset points',color='white',fontsize=10,weight='bold',bbox=dict(boxstyle='round,pad=.25',facecolor='#192e3a',edgecolor=colors[i],alpha=.96),arrowprops=dict(arrowstyle='-',color=colors[i]))
 ax.set_title(title,fontsize=15,weight='bold');ax.set_xticks([]);ax.set_yticks([])
fig.suptitle('WORLD107：国域が未割当の5つの地理参考',fontsize=21,weight='bold')
fig.text(.5,.07,'色付き＝復元された未割当の陸地候補。その国境・独立・自治・人口は未確定。',ha='center',fontsize=13)
fig.legend(handles=[Patch(color='#dedbd1',label='既存候補陸地'),Patch(color='#a5adaf',label='別の保留陸地'),Patch(color='#203d51',label='水域')],loc='lower center',bbox_to_anchor=(.5,.005),ncol=3,frameon=False)
fig.subplots_adjust(top=.85,bottom=.15,wspace=.05,left=.04,right=.96);fig.savefig(o/'five-region-geography.png',dpi=160,bbox_inches='tight',facecolor='white');plt.close(fig)
