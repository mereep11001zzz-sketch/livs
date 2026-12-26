import json,hashlib,heapq,math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
O=Path('/tmp/livs-w106-east')
# Import only deterministic source loading/diagnostics and the A/B/C in-memory alternatives.
p=O/'build-east.py';ns={'__file__':str(p),'__name__':'_east_c2_test'};exec(compile(p.read_text().split('report=[];')[0],str(p),'exec'),ns)
land,ocean,corr,route=ns['variants']['C'];ol=ns['ol'];oo=ns['oo'];w=ns['w'];ix=ns['ix'];shape=ns['shape'];rows=ns['rows'];cols=ns['cols'];A=ns['A'];restore_raw=ns['restore_raw'];C0=np.load(O/'east-C-hybrid.npz');assert np.array_equal(C0['land'],land)
base=json.load(open(O/'east-review.json'));c0=next(q for q in base['variants'] if q['variant']=='C')
need=math.ceil(.75*c0['comparison_ref_coverage']['EGY']['reference_warped_global_cells'])-c0['comparison_ref_coverage']['EGY']['original_alignment_after_global_overlap'];assert need==212
# Avoid blocking any additional W85 shipping path or port ocean cell, avoid canal buffer entirely.
routeMask=np.zeros(shape,bool);portMask=np.zeros(shape,bool);y0,y1,x0,x1=ns['y0'],ns['y1'],ns['x0'],ns['x1'];W=ns['W']; ids=ns['ids'];asub=ns['asub']
for v in ns['sea_paths'].values():
 y,x=np.divmod(v,W);m=(y>=y0)&(y<y1)&(x>=x0)&(x<x1);routeMask[y[m]-y0,x[m]-x0]=True
for p0 in ns['ports']:
 k=p0.get('port_ocean_cell')
 if k is None:continue
 y,x=divmod(int(k),W)
 if y0<=y<y1 and x0<=x<x1:portMask[y-y0,x-x0]=True
avail=restore_raw&(w==ix['EGY'])&~land&~corr&~routeMask&~portMask
# Grow one compact connected addition immediately next to existing Egyptian reference land.
# Rank candidate components by connected reach and nearest old land. Use local distance + deterministic tie.
labels,n=ndi.label(avail);seeds=avail&ndi.binary_dilation(land&(w==ix['EGY']));reachable=np.unique(labels[seeds]);reachable=reachable[reachable>0];sizes=np.bincount(labels.ravel());chosen=max(reachable,key=lambda k:(sizes[k],-k));assert sizes[chosen]>=need,(sizes[chosen],need)
v=labels==chosen;front=seeds&v
# choose frontier point close to native current shoreline and far from old routes to avoid thin path growth
ed=ndi.distance_transform_edt(~(land&(w==ix['EGY'])));rd=ndi.distance_transform_edt(~(routeMask|portMask))
f=np.argwhere(front);scores=rd[front];origin=tuple(f[np.argmax(scores)]);delta=np.zeros(shape,bool);heap=[]; seen=set()
def enqueue(y,x):
 if 0<=y<shape[0] and 0<=x<shape[1] and v[y,x] and not delta[y,x] and (y,x) not in seen:
  seen.add((y,x));dist=(y-origin[0])**2+(x-origin[1])**2;heapq.heappush(heap,(dist+.1*ed[y,x]**2,y,x))
enqueue(*origin)
while heap and delta.sum()<need:
 _,y,x=heapq.heappop(heap);delta[y,x]=True
 for dy,dx in [(1,0),(-1,0),(0,1),(0,-1)]:enqueue(y+dy,x+dx)
assert delta.sum()==need and ndi.label(delta)[1]==1 and not np.any(delta&(routeMask|portMask|corr))
c2=land|delta;oc2=ocean&~delta;assert np.array_equal(c2[ns['protect']],ol[ns['protect']])
path=ns['actual_marine_path'](oc2,2);assert path is not None
total=ns['L'].copy();total[ns['sl']]=c2;assert not ns['land_connected'](ns['global_west'],ns['global_east'],total)
added=c2&~ol;rem=ol&~c2;assert not rem.any();assert int(added.sum())==731+need
flat=np.flatnonzero(added);globalcells=(flat//shape[1]+y0)*W+flat%shape[1]+x0;sea_imp=[{'id':k,'new_land_path_cells':int(np.isin(v,globalcells).sum())} for k,v in ns['sea_paths'].items() if np.isin(v,globalcells).any()]
ports=[{'hub_id':q['hub_id'],'port_ocean_cell':q['port_ocean_cell']} for q in ns['ports'] if q.get('port_ocean_cell') is not None and int(q['port_ocean_cell']) in set(globalcells.tolist())]
assert sea_imp==c0['old_sea_route_candidates_intersecting_added_land'] and ports==c0['old_selected_port_ocean_cells_new_land']
f=O/'east-C2-hybrid.npz';np.savez_compressed(f,rows=rows,cols=cols,land=c2,original_land=ol,ocean=oc2,original_ocean=oo,changed_mask=added,added_land=added,removed_land=rem,reference_code_index=w.astype(np.uint16),diagnostic_ocean_corridor=corr,diagnostic_route_local_yx=path.astype(np.int16),old_territory_index=asub,additional_EGY_reference_land=delta)
d={'status':'C2 local hybrid comparison only, no territory assignment or adoption','patch':f.name,'patch_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'original_effective_land_decoded_sha':ns['hsh'](ns['L']),'original_effective_ocean_decoded_sha':ns['hsh'](ns['sea']),'additional_egy_reference_cells':need,'additional_delta_connected_components':1,'added_land_cells':int(added.sum()),'removed_land_cells':0,'land_area_delta_km2':float(added.sum()*A),'additional_area_km2':float(need*A),'EGY_original_warped_reference_cells':8510,'EGY_original_land_overlap_cells':6089,'C_overlap_cells':6171,'C2_overlap_cells':6383,'C2_overlap_pct':6383*100/8510,'new_land_reference_code_counts':{ns['code'][k]:int(v) for k,v in zip(*np.unique(w[added],return_counts=True))},'marine_4neighbor_5x5_clearance_pass':True,'existing_mainland_separation_preserved':True,'existing_ID_cells_changed':0,'hub_positions_changed':0,'existing_hubs_preserved':397,'old_sea_routes_impact_unchanged_from_C':True,'old_port_impact_unchanged_from_C':True,'old_sea_routes_affected':sea_imp,'old_port_ocean_cells_affected':ports,'warning':'75% is a diagnostic screening threshold, not a geography adoption criterion; this restores only minimal adjacent source geometry without additional known route/port interference. Existing land remains unchanged, new land unassigned; unknown height/depth/resources require recalculation.'}
(O/'east-C2-review.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name();fig,ax=plt.subplots(1,2,figsize=(12,7),layout='constrained')
for a,z,title in [(ax[0],land,'C：部分回復（731セル）'),(ax[1],c2,'C2：EGY参照隣接回復（943セル）')]:
 rgb=np.full(shape+(3,),[.80,.88,.92]);rgb[ol]=[.72,.75,.64];rgb[z&~ol]=[.40,.64,.42];rgb[delta&z]=[.84,.57,.22];rgb[corr&~z]=[.25,.63,.82];a.imshow(rgb,origin='upper',interpolation='nearest');a.set_xticks([]);a.set_yticks([]);a.set_title(title);a.plot(path[:,1],path[:,0],c='#15456a',lw=.7)
fig.suptitle('WORLD106｜東地中海 C対C2：境界未配分・海峡接続維持',fontsize=17)
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color=v,label=k) for k,v in [('元陸地',[.72,.75,.64]),('C追加陸候補',[.40,.64,.42]),('C2追加EGY参照陸候補',[.84,.57,.22]),('海路診断幅',[.25,.63,.82])]],ncol=4,loc='lower center')
fig.savefig(O/'east-C2-comparison.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
print(d)
