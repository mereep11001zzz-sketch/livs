import json,hashlib,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
src,work,out=map(Path,sys.argv[1:4]);W,H=3000,1500;N=H*W;area=4*np.pi*1250**2/N
country=np.load(src/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel()
records=json.loads((src/'recommended-country-candidates.json').read_text())
load=lambda k,d:np.fromfile(work/('C-'+k+'.bin'),dtype=d)
l=load('land','u1')>0;z=load('z','<i2');n=load('next','<i4');o=load('out','<i4');acc=load('acc','<i4');sp=load('spill','<i4')
ids=np.flatnonzero(l&(n>=0));end=n[ids];groups={};old_l=np.fromfile(work/'old-land.bin',dtype='u1')>0;old_out=np.fromfile(work/'old-out.bin',dtype='<i4')
for r in records:
 code=int(r['W106_numeric_pending_code']);i=np.flatnonzero(country==code);assert len(i)==r['land_cells'] and l[i].all() and not old_l[i].any()
 mask=country==code;sea=o[i]<=N;term=np.unique(o[i]);sea_ids=term[term<=N]-1;foreign_out=~mask[sea_ids]
 ex=ids[mask[ids]&~mask[end]];im=ids[~mask[ids]&mask[end]]
 direct=i[n[i]<0];up=(sp[i]-z[i].astype('i4'))
 # Conceptual terminal basin areas including territories outside the new region.
 lookup=np.unique(o[i]);groupmask=np.isin(o,lookup)&l
 g={'country_name_ja':r['country_name_ja'],'reference':r['reference'],'code':code,'land_cells':len(i),'land_area_km2':len(i)*area,'elevation_m':[int(z[i].min()),float(np.median(z[i])),int(z[i].max())],'to_sea_terminal_cells':int(sea.sum()),'to_unassigned_inland_water_cells':int((~sea).sum()),'distinct_sea_terminal_outlets':int(len(sea_ids)),'distinct_unassigned_water_outlets':int((term>N).sum()),'sea_outlet_in_region_count':int((~foreign_out).sum()),'sea_outlet_outside_region_count':int(foreign_out.sum()),'direct_terminating_land_cells':len(direct),'positive_diagnostic_fill_cells':int((up>0).sum()),'maximum_diagnostic_fill_m':int(up.max()),'topology_edges_export_to_other_territories':len(ex),'topology_edges_import_from_other_territories':len(im),'outgoing_other_territory_numeric_codes':np.unique(country[n[ex]]).tolist(),'incoming_other_territory_numeric_codes':np.unique(country[im]).tolist(),'total_matching_outlet_catchment_cells_world':int(groupmask.sum()),'matching_outlet_catchment_cells_outside_own_area':int((groupmask&~mask).sum()),'physical_available_runoff':None,'physical_water_supply':None}
 groups[r['reference']]=g
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'territorial-allocation-candidate.npz',src/'recommended-country-candidates.json']}
(out/'five-country-water-review.json').write_text(json.dumps({'status':'territorial basin association counts; no water budget/capacity, cross-country basin may overlap across summaries; W106 pending tokens interpreted only as approved new country reference group boundaries','input_sha256':hashes,'records':groups},ensure_ascii=False,indent=2)+'\n')
print(json.dumps(groups,ensure_ascii=False,indent=2))
# two region views: old land whose terminal changes, new land and water closure. No geographic imprecision hiding.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP';fig,axs=plt.subplots(1,3,figsize=(14,9),facecolor='#f6f4ec',constrained_layout=True)
reg=np.zeros((H,W),np.uint8)
for k,i in [('central',1),('arabia',3)]:
 p=np.load(src/(k+'.npz'));reg[p['rows'],p['cols']]=i
p=np.load(src/'east-C2-hybrid.npz');yy,xx=np.where(p['added_land']);reg[p['rows'][yy],p['cols'][xx]]=2
assert np.array_equal(reg.ravel()>0,l&~old_l)
changed=old_l&(o!=old_out)
ocean=load('sea','u1')>0;lost=(np.fromfile(work/'old-sea.bin',dtype='u1')>0)&~ocean&~l
rgb=np.full((N,3),[.80,.88,.91]);rgb[l]=[.88,.86,.78];rgb[changed]=[.84,.43,.34];rgb[l&~old_l]=[.25,.60,.41];rgb[~(l|ocean)]=[.29,.64,.74]
for ri,name,a in zip([1,2,3],['中央海峡','東地中海','アラビア海峡'],axs):
 y,x=np.where(reg==ri);r0,r1=y.min()-30,y.max()+31;c0,c1=x.min()-30,x.max()+31
 a.imshow(rgb.reshape(H,W,3)[r0:r1,c0:c1],interpolation='nearest');a.set_axis_off();a.set_title(name,fontsize=16)
 for rec in groups.values():
  m=(country==rec['code']).reshape(H,W)[r0:r1,c0:c1]
  if m.any():
   a.contour(m,levels=[.5],colors='white',linewidths=.9)
   yy,xx=np.where(m);a.annotate(rec['country_name_ja'],(xx.mean(),yy.mean()),xytext=(9,-10),textcoords='offset points',fontsize=9,color='#152c38',bbox=dict(fc='white',ec='#2b5561',alpha=.92,pad=3),arrowprops=dict(arrowstyle='-',color='#274754'))
 y,x=np.where(lost.reshape(H,W)[r0:r1,c0:c1]);a.scatter(x,y,s=28,marker='D',facecolor='#ffde6c',edgecolor='#744919',linewidth=1)
fig.suptitle('LIVS｜WORLD108 新陸地と旧流域の流出口変更',fontsize=19,fontweight='bold')
fig.legend(handles=[Patch(fc='#409968',label='新しい陸地'),Patch(fc='#d66d56',label='旧陸地で流出口が変更'),Patch(fc='#e0dbca',label='旧陸地で流出口を維持'),Patch(fc='#4aa3bd',label='水位未確定内陸水域'),Patch(fc='#ffde6c',label='新たに孤立した旧海域2セル')],loc='lower center',bbox_to_anchor=(.5,-.01),ncol=3,frameon=False)
fig.savefig(out/'LIVS-WORLD108-outlet-change.png',dpi=125,bbox_inches='tight')
from PIL import Image
p=out/'LIVS-WORLD108-outlet-change.png';Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
