"""Fixed W107 region and terrain C cut, physical slope/footprint sensitivity only.
Usage: python land-capacity.py SOURCE_DIR OUTPUT_DIR.
No allocation of people, housing, water or political territory."""
import sys,pathlib,json,numpy as np
from scipy.ndimage import label
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
s,o=map(pathlib.Path,sys.argv[1:]);o.mkdir(exist_ok=True,parents=True)
j=json.loads((s/'recommended-country-candidates.json').read_text());a=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'];land=np.load(s/'combined-land-topology.npz')['landmask']
w=np.load(s/'elevation-candidate.npz');z=w['height_m'].copy();q=np.load(s/'island-patch.npz');r0,r1,c0,c1=q['crop'];z[r0:r1,c0:c1]=q['height_m']
c=np.load(s/'terrain-C-patch.npz');z[c['rows'],c['cols']]=c['height_m']
H,W=a.shape;R=1250;cellarea=4*np.pi*R**2/(H*W)
lat=np.arcsin(1-2*(np.arange(H)+.5)/H)
dx=2*R*np.arcsin(np.clip(np.cos(lat)*np.sin(np.pi/W),0,1));dy=R*np.abs(np.diff(lat))
out=[];step=np.array([[0,1,0],[1,1,1],[0,1,0]])
for i,r in enumerate(j):
 mask=a==r['W106_numeric_pending_code'];yy,xx=np.nonzero(mask);assert mask.sum()==r['land_cells'];zs=z[yy,xx];assert np.all(zs>0)
 grade=np.zeros(yy.size);count=np.zeros(yy.size,dtype=int)
 for by,bx in [[1,0],[-1,0],[0,1],[0,-1]]:
  y=np.clip(yy+by,0,H-1);x=(xx+bx)%W;valid=land[y,x]
  dist=dx[yy] if bx else dy[np.minimum(yy,y)]
  gr=np.abs(z[y,x].astype(float)-zs.astype(float))/dist/10
  grade=np.maximum(grade,np.where(valid,gr,0));count+=valid
 area_urban=r['conditional_urban_70pct_comparison']*120/1e6;area_rural=r['conditional_rural_30pct_comparison']*250/1e6;area_target=area_urban+area_rural
 sens=[]
 for maxgrade in [2,6,12]:
  ok=(count>0)&(grade<=maxgrade);n=int(ok.sum());flat=cellarea*n
  sens.append({'max_land_neighbor_grade_pct':maxgrade,'screened_cells':n,'screened_area_km2':round(flat,3),'target_footprint_fraction_pct':round(area_target/flat*100,3) if flat else None,'component_count':int(label(np.isin(np.arange(H*W).reshape(H,W),yy[ok]*W+xx[ok]),structure=step)[1])})
 out.append({'reference':r['reference'],'country_name_ja':r['country_name_ja'],'design_id':f'P{143+i:03}','conditional_reference_budget':r['conditional_reference_budget_population'],'land_cells':int(mask.sum()),'area_km2':round(cellarea*mask.sum(),3),'elevation_min_p50_p95_max_m':np.percentile(zs,[0,50,95,100]).tolist(),'max_neighbor_grade_p50_p95_max_pct':np.percentile(grade[count>0],[50,95,100]).tolist(),'no_land_neighbor_cells':int((count==0).sum()),'W88_footprint_proxy_km2':round(area_target,3),'urban_footprint_proxy_km2':round(area_urban,3),'rural_footprint_proxy_km2':round(area_rural,3),'sensitivity':sens,'actual_housing_water_supply_capacity':None})
assert sum(x['land_cells'] for x in out)==4043
assert sum(x['conditional_reference_budget'] for x in out)==1362179
(o/'land-capacity-sensitivity.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
fig,(ax1,ax2)=plt.subplots(1,2,figsize=(12,5.8),gridspec_kw={'width_ratios':[1.5,1]})
labels=[r['country_name_ja'] for r in out];col=['#4a7d91','#d2a24c','#87b6a2'];y=np.arange(len(out))
for k,t in enumerate([2,6,12]):
 vals=[x['sensitivity'][k]['screened_area_km2']/x['area_km2']*100 for x in out];ax1.barh(y+(k-1)*.23,vals,.21,label=f'{t}%以下',color=col[k])
ax1.set_yticks(y,labels);ax1.invert_yaxis();ax1.set_xlim(0,102);ax1.set_xlabel('粗い標高差で選別した面積割合（%）');ax1.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncol=3,frameon=False);ax1.grid(axis='x',alpha=.2)
dens=[x['sensitivity'][1]['target_footprint_fraction_pct'] for x in out]
ax2.barh(y,[x or 0 for x in dens],.5,color='#6b8c99');ax2.set_yticks(y,labels);ax2.invert_yaxis();ax2.set_xlabel('6%以下の面積に対する\n住宅・生活用地の比較目安（%）');ax2.grid(axis='x',alpha=.2)
for yi,v in enumerate(dens):
 if v is not None: ax2.text(v+.05,yi,f'{v:.1f}%',va='center',fontsize=10)
ax2.set_xlim(0,max(dens)*1.28)
fig.suptitle('WORLD108｜新5国の地形・生活用地の成立条件（候補）',fontsize=18,weight='bold');fig.text(.5,.04,'C標高のセル中心間計算。住宅・農地・上水・実道路の収容能力ではない。',ha='center',fontsize=11)
fig.tight_layout(rect=[0,.10,1,.91]);fig.savefig(o/'five-country-land-sensitivity.png',dpi=170,bbox_inches='tight');plt.close(fig)
print(json.dumps(out,ensure_ascii=False))
